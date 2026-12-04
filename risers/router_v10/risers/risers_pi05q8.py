"""8-bit weights for pi0.5 DROID (openpi, JAX), to fit v3 + pi0.5 + FLUX on the 24 GB slice (user's go-ahead 2026-12-03).

Import before openpi builds the policy; RISERS_PI05_Q8=1 turns it on. It patches two openpi functions:
  - models.model.restore_params: reads the checkpoint into CPU memory (bf16) instead of the GPU, quantizes the big
    weight tensors of both Gemma transformers (PaliGemma 2B and the 300M action expert: attention and MLP einsum
    weights, stacked over the 18 layers) to int8 with one bf16 scale per slice along axis -2 (absmax / 127), and puts
    them on the GPU as QArray(int8, scale); every other tensor goes to the GPU in bf16 as before.
  - BaseModelConfig.load: the same as openpi's, with the shape check done on the QArray shapes.
openpi casts every Gemma weight with `.astype(x.dtype)` right before its einsum/dot; QArray.astype returns
int8 * scale in that dtype, so XLA dequantizes inside the layer scan, one layer at a time (W8A16). The SigLIP image
encoder and the token embedding stay bf16.
"""
import os
import time
from pathlib import Path

import jax
import jax.numpy as jnp
import numpy as np
from jax import tree_util

ENABLED = os.environ.get('RISERS_PI05_Q8', '1') != '0'
MIN_NUMEL = int(os.environ.get('RISERS_PI05_Q8_MIN', str(1 << 20)))


def log(msg):
    print(f'[risers-pi05q8] {msg}', flush=True)


@tree_util.register_pytree_node_class
class QArray:
    """An int8 tensor with bf16 scales (keepdims on axis -2); behaves like the bf16 weight where openpi uses it."""

    def __init__(self, q, s):
        self.q, self.s = q, s

    def tree_flatten(self):
        return (self.q, self.s), None

    @classmethod
    def tree_unflatten(cls, aux, children):
        return cls(*children)

    @property
    def shape(self):
        return self.q.shape

    @property
    def ndim(self):
        return len(self.q.shape)

    @property
    def dtype(self):
        return self.s.dtype

    def astype(self, dtype):
        return self.q.astype(dtype) * self.s.astype(dtype)

    def __getitem__(self, index):  # w_gating[0]: index leading (non-scale) axes only
        return QArray(self.q[index], self.s[index])

    def __jax_array__(self):
        return self.astype(self.s.dtype)


def _is_target(path: tuple, v) -> bool:
    keys = [str(k) for k in path]
    return ('llm' in keys and any(k.startswith('layers') for k in keys) and getattr(v, 'ndim', 0) >= 3
            and int(np.prod(v.shape)) >= MIN_NUMEL)


def quantize_np(w) -> tuple[np.ndarray, np.ndarray]:
    """int8 values and bf16 scales (absmax / 127 over axis -2, keepdims), computed per leading slice to limit RAM."""
    w = np.asarray(w)
    q = np.empty(w.shape, np.int8)
    s = np.empty(w.shape[:-2] + (1, w.shape[-1]), jnp.bfloat16)
    for i in np.ndindex(*w.shape[:-2]):
        x = w[i].astype(np.float32)
        sc = np.maximum(np.abs(x).max(axis=0, keepdims=True) / 127.0, 1e-12)
        q[i] = np.clip(np.rint(x / sc), -127, 127).astype(np.int8)
        s[i] = sc.astype(jnp.bfloat16)
    return q, s


def quantize_tree(flat: dict, put=jax.device_put) -> tuple[dict, dict]:
    out, stats = {}, {'n': 0, 'numel': 0, 'max_rel_err': 0.0}
    for path, v in flat.items():
        if _is_target(path, v):
            q, s = quantize_np(v)
            w32 = np.asarray(v, np.float32)
            err = float(np.linalg.norm(q.astype(np.float32) * s.astype(np.float32) - w32) / max(np.linalg.norm(w32), 1e-12))
            stats['max_rel_err'] = max(stats['max_rel_err'], err)
            stats['n'] += 1
            stats['numel'] += q.size
            out[path] = QArray(put(q), put(s))
            del w32
        else:
            out[path] = put(np.asarray(v))
    return out, stats


def apply():
    if not ENABLED:
        log('off (RISERS_PI05_Q8=0): bf16 weights')
        return
    from flax import traverse_util
    from flax import nnx
    import openpi.models.model as _model
    import openpi.shared.array_typing as at

    original_restore = _model.restore_params

    def restore_params(params_path, *, restore_type=jax.Array, dtype=None, sharding=None):
        t0 = time.monotonic()
        pre = Path(str(params_path)).parent / 'params_q8.safetensors'
        if pre.exists():  # the image ships the int8 file (convert_pi05_q8.py), not the float32 orbax params
            flat = load_q8_file(pre)
            log(f'loaded {pre.name}: {sum(isinstance(v, QArray) for v in flat.values())} int8 tensors, '
                f'{time.monotonic() - t0:.0f} s; GPU in use {gpu_bytes() / 2**30:.2f} GiB')
            return traverse_util.unflatten_dict(flat)
        params = original_restore(params_path, restore_type=np.ndarray, dtype=dtype)
        flat, stats = quantize_tree(traverse_util.flatten_dict(params))
        log(f"{stats['n']} tensors int8 ({stats['numel'] / 1e9:.2f}B weights), max relative error "
            f"{stats['max_rel_err']:.4f}, {time.monotonic() - t0:.0f} s; GPU in use {gpu_bytes() / 2**30:.2f} GiB")
        return traverse_util.unflatten_dict(flat)

    def load(self, params, *, remove_extra_params: bool = True):
        model = nnx.eval_shape(self.create, jax.random.key(0))
        graphdef, state = nnx.split(model)
        expected = traverse_util.flatten_dict(state.to_pure_dict())
        got = traverse_util.flatten_dict(params)
        if remove_extra_params:
            got = {k: v for k, v in got.items() if k in expected}
        missing = [k for k in expected if k not in got]
        bad = [k for k in got if tuple(got[k].shape) != tuple(expected[k].shape)]
        if missing or bad:
            raise ValueError(f'[risers-pi05q8] params do not match the model: missing {missing[:3]}, shape {bad[:3]}')
        state.replace_by_pure_dict(traverse_util.unflatten_dict(got))
        return nnx.merge(graphdef, state)

    _model.restore_params = restore_params
    _model.BaseModelConfig.load = load
    log('on: Gemma layer weights load as int8 (scales on axis -2), compute in bf16')


def load_q8_file(path) -> dict:
    """{path tuple: QArray or bf16 array} on the GPU from a params_q8.safetensors file."""
    from safetensors import safe_open
    flat = {}
    with safe_open(str(path), framework='flax') as f:
        keys = list(f.keys())
        for key in keys:
            if key.endswith('#s'):
                continue
            if key.endswith('#q'):
                base = key[:-2]
                flat[tuple(base.split('/'))] = QArray(f.get_tensor(key), f.get_tensor(base + '#s'))
            else:
                flat[tuple(key.split('/'))] = f.get_tensor(key)
    return flat


def gpu_bytes() -> int:
    try:
        return int(jax.devices()[0].memory_stats().get('bytes_in_use', 0))
    except Exception:
        return 0


apply()

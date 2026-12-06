"""Writes <checkpoint>/params_q8.safetensors from openpi's orbax params of pi05_droid_jointpos: the Gemma layer
weights that risers_pi05q8 quantizes as int8 + bf16 scales (`<path>#q`, `<path>#s`), every other tensor as bf16.
The image then ships this file (~4.3 GB) instead of the 12.4 GB float32 orbax params. Usage: <checkpoint dir>"""
import os, sys, types
from pathlib import Path
sys.modules.setdefault('openpi.models_pytorch', types.ModuleType('openpi.models_pytorch'))
sys.modules.setdefault('openpi.models_pytorch.pi0_pytorch', types.ModuleType('openpi.models_pytorch.pi0_pytorch'))
os.environ['RISERS_PI05_Q8'] = '0'  # only the helpers; restore with openpi's own function
import numpy as np, jax.numpy as jnp, torch
from flax import traverse_util
from safetensors.torch import save_file
import openpi.models.model as _model
import risers_pi05q8 as Q

ck = Path(sys.argv[1])
params = _model.restore_params(ck / 'params', restore_type=np.ndarray, dtype=jnp.bfloat16)
flat = traverse_util.flatten_dict(params)
bf = lambda a: torch.from_numpy(np.ascontiguousarray(np.asarray(a, jnp.bfloat16)).view(np.int16)).view(torch.bfloat16)
out, n, numel, err = {}, 0, 0, 0.0
for path, v in flat.items():
    key = '/'.join(map(str, path))
    if Q._is_target(path, v):
        q, s = Q.quantize_np(v)
        w = np.asarray(v, np.float32)
        err = max(err, float(np.linalg.norm(q.astype(np.float32) * s.astype(np.float32) - w) / max(np.linalg.norm(w), 1e-12)))
        out[key + '#q'], out[key + '#s'] = torch.from_numpy(q), bf(s)
        n += 1; numel += q.size
    else:
        out[key] = bf(v)
save_file(out, str(ck / 'params_q8.safetensors'))
print(f'{n} tensors int8 ({numel / 1e9:.2f}B), {len(flat) - n} bf16, max relative error {err:.4f}, '
      f'{(ck / "params_q8.safetensors").stat().st_size / 1e9:.2f} GB')

"""Loads FLUX's Qwen3-VL text encoder from risers_q8.safetensors (int8 language model, see convert_te_q8.py) when
that file is in the text encoder folder; otherwise transformers loads the bf16 shards as before. Imported by
backend_fit.py in BFL's environment, before the policy builds its text encoder. The encoder runs on the CPU in bf16,
as before: the int8 weights are only how the image stores them (4.0 GB instead of 8.9 GB)."""
import os
import time
from pathlib import Path

import torch


def _log(msg: str) -> None:
    print(f'[risers-te-q8] {msg}', flush=True)


def _folder(spec, kwargs) -> Path | None:
    """The text encoder folder in the local Hugging Face cache, found by path: huggingface_hub's own lookup refuses a
    snapshot whose file list is incomplete, and this image leaves the bf16 shards out on purpose."""
    sub = kwargs.get('subfolder') or ''
    if os.path.isdir(str(spec)):
        return Path(spec) / sub
    try:
        from huggingface_hub import constants
        repo = Path(constants.HF_HUB_CACHE) / ('models--' + str(spec).replace('/', '--'))
        rev = kwargs.get('revision') or 'main'
        if not (repo / 'snapshots' / rev).is_dir() and (repo / 'refs' / rev).is_file():
            rev = (repo / 'refs' / rev).read_text().strip()
        folder = repo / 'snapshots' / rev / sub
        if folder.is_dir():
            return folder
        _log(f'no local folder {folder}')
    except Exception as error:  # noqa: BLE001 - fall back to transformers' own load
        _log(f'no local folder for {spec!r}: {type(error).__name__}: {error}')
    return None


def _fill(model, path: Path, dtype: torch.dtype) -> set:
    """Copies every tensor of the file into the model's own tensors, one at a time (int8 ones scaled back to dtype),
    so RAM holds the model plus one tensor, not a second copy. Returns the keys it filled."""
    from safetensors import safe_open
    own = model.state_dict(keep_vars=True)
    done = set()
    with torch.no_grad(), safe_open(str(path), framework='pt') as f:
        for key in f.keys():
            if key.endswith('#s'):
                continue
            base = key[:-2] if key.endswith('#q') else key
            if base not in own:
                raise RuntimeError(f'[risers-te-q8] {path} has {base}, which the model lacks')
            if key.endswith('#q'):
                value = f.get_tensor(key).to(dtype)
                value.mul_(f.get_tensor(base + '#s').to(dtype)[:, None])
            else:
                value = f.get_tensor(key)
            own[base].copy_(value)
            done.add(base)
    return done


def install() -> None:
    import transformers
    cls = transformers.Qwen3VLForConditionalGeneration
    original = cls.from_pretrained.__func__

    def from_pretrained(klass, spec, *args, **kwargs):
        folder = _folder(spec, kwargs)
        q8 = folder / 'risers_q8.safetensors' if folder is not None else None
        if q8 is None or not q8.exists():
            return original(klass, spec, *args, **kwargs)
        t0 = time.monotonic()
        dtype = kwargs.get('torch_dtype') or kwargs.get('dtype') or torch.bfloat16
        config = transformers.AutoConfig.from_pretrained(str(folder))
        previous = torch.get_default_dtype()
        torch.set_default_dtype(dtype)
        try:
            with _no_init():
                model = klass(config)
        finally:
            torch.set_default_dtype(previous)
        t1 = time.monotonic()
        done = _fill(model, q8, dtype)
        missing = [k for k in model.state_dict() if k not in done]
        lm_missing = [k for k in missing if not k.startswith('model.visual.') and k != 'lm_head.weight']
        if lm_missing:
            raise RuntimeError(f'[risers-te-q8] {q8} does not fit the model: missing {lm_missing[:5]}')
        if 'lm_head.weight' in missing:
            model.tie_weights()
        model.eval()
        _log(f'text encoder from {q8.name} in {time.monotonic() - t0:.0f} s (build {t1 - t0:.0f} s; {len(missing)} vision/tied tensors not '
             f'loaded; FLUX encodes text only)')
        return model

    cls.from_pretrained = classmethod(from_pretrained)
    _log('on')


class _no_init:
    """Skips the random init of a model about to be overwritten (transformers' own context if it has one)."""

    def __enter__(self):
        self._ctx = None
        for where in ('transformers.initialization', 'transformers.modeling_utils'):
            try:
                mod = __import__(where, fromlist=['no_init_weights'])
                self._ctx = mod.no_init_weights()
                break
            except (ImportError, AttributeError):
                continue
        if self._ctx is not None:
            self._ctx.__enter__()
        return self

    def __exit__(self, *exc):
        if self._ctx is not None:
            return self._ctx.__exit__(*exc)
        return False


if os.environ.get('RISERS_TE_Q8', '1') != '0':
    install()

"""Writes risers_q8.safetensors into FLUX's text_encoder folder (Qwen3-VL-4B): the language model only (FLUX encodes
text, never images, so the vision tower is left out), every 2-D weight of at least 1M values as int8 with one bf16
scale per row (`<key>#q`, `<key>#s`), the rest bf16. risers_flux_te_q8 loads it back to bf16 on the CPU.
Usage: convert_te_q8.py <text_encoder dir>"""
import json, sys
from pathlib import Path
import torch
from safetensors import safe_open
from safetensors.torch import save_file

d = Path(sys.argv[1])
index = json.loads((d / 'model.safetensors.index.json').read_text())['weight_map']
out, n, numel, err, dropped = {}, 0, 0, 0.0, 0
for shard in sorted(set(index.values())):
    with safe_open(str(d / shard), framework='pt') as f:
        for key in f.keys():
            if not key.startswith(('model.language_model.', 'lm_head.')):
                dropped += 1
                continue
            w = f.get_tensor(key)
            if w.ndim == 2 and w.numel() >= 1 << 20 and w.is_floating_point():
                x = w.to(torch.float32)
                s = (x.abs().amax(dim=1) / 127.0).clamp_min(1e-12)
                q = torch.round(x / s[:, None]).clamp_(-127, 127).to(torch.int8)
                err = max(err, ((q.float() * s[:, None] - x).norm() / x.norm().clamp_min(1e-12)).item())
                out[key + '#q'], out[key + '#s'] = q, s.to(torch.bfloat16)
                n += 1; numel += q.numel()
            else:
                out[key] = w.to(torch.bfloat16) if w.is_floating_point() else w
save_file(out, str(d / 'risers_q8.safetensors'))
print(f'{n} weights int8 ({numel / 1e9:.2f}B), {dropped} vision tensors left out, max relative error {err:.4f}, '
      f'{(d / "risers_q8.safetensors").stat().st_size / 1e9:.2f} GB')

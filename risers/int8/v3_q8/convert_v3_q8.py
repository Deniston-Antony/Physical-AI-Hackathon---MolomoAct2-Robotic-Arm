"""Writes model_q8.pt next to MolmoBot-Img-DROID's model.pt: the 144 LLM-block linear weights (the ones risers_v3q8
swaps) as int8 + one bf16 scale per output row (`<key>.q8`, `<key>.q8scale`), every other tensor as bf16. The image
then ships model_q8.pt instead of the 10 GB bf16 model.pt (about 6.4 GB). Usage: convert_v3_q8.py <checkpoint dir>"""
import sys
from pathlib import Path
import torch
from olmo.models.model_config import BaseModelConfig
import risers_v3q8 as Q

ck = Path(sys.argv[1])
cfg = BaseModelConfig.load(str(ck / 'config.yaml'), key='model')
with torch.device('meta'):
    model = cfg.build_model()
names = [n for n, m in model.named_modules()
         if type(m) is torch.nn.Linear and n.startswith(Q.PREFIX) and m.weight.numel() >= Q.MIN_NUMEL]
targets = {f'{n}.weight' for n in names}
state = torch.load(ck / 'model.pt', map_location='cpu', weights_only=True, mmap=True)
out, max_err, numel = {}, 0.0, 0
for k, v in state.items():
    if k in targets:
        w = v.to(torch.float32)
        scale = (w.abs().amax(dim=1) / 127.0).clamp_min(1e-12)
        q = torch.round(w / scale[:, None]).clamp_(-127, 127).to(torch.int8)
        max_err = max(max_err, ((q.float() * scale[:, None] - w).norm() / w.norm().clamp_min(1e-12)).item())
        out[f'{k}.q8'], out[f'{k}.q8scale'] = q, scale.to(torch.bfloat16)
        numel += q.numel()
    else:
        out[k] = v.to(torch.bfloat16) if v.is_floating_point() else v
assert len(targets) == len(names) and all(f'{t}.q8' in out for t in targets), 'a target weight is missing'
torch.save(out, ck / 'model_q8.pt')
print(f'{len(targets)} weights int8 ({numel / 1e9:.2f}B), max relative error {max_err:.4f}, '
      f'{(ck / "model_q8.pt").stat().st_size / 1e9:.2f} GB')

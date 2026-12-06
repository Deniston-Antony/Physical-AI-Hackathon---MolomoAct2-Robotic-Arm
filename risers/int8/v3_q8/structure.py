"""Lists MolmoBot-Img-DROID's parameters by part and its nn.Linear sizes (meta device: no GPU, no weights read)."""
import collections
from pathlib import Path
import torch
from olmo.models.model_config import BaseModelConfig
ck = Path('/opt/molmobot/MolmoBot-Img-DROID')
cfg = BaseModelConfig.load(str(ck / 'config.yaml'), key='model')
with torch.device('meta'):
    m = cfg.build_model()
by = collections.Counter()
for n, p in m.named_parameters():
    by['.'.join(n.split('.')[:2])] += p.numel()
for k, v in by.most_common(): print(f'{k:50} {v/1e6:9.1f} M')
print('total', sum(by.values())/1e9, 'B')
lin = collections.Counter(); big = 0; types = collections.Counter()
for n, mod in m.named_modules():
    types[type(mod).__name__] += 1
    if isinstance(mod, torch.nn.Linear):
        key = '.'.join(n.split('.')[:2]); lin[key] += mod.weight.numel()
        if mod.weight.numel() >= 1 << 20: big += mod.weight.numel()
print('Linear by part (M):', {k: round(v/1e6) for k, v in lin.items()}); print('Linear >=1M total', big/1e9, 'B')
print('module types:', types.most_common(25))
for n, mod in list(m.named_modules())[:0]: pass
names = [n for n, _ in m.named_modules()]
print('sample names:', [n for n in names if '.0.' in n][:40])

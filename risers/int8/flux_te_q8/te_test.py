"""Embeds a few task strings with FLUX's own Qwen3VLEmbedder; RISERS_TE_Q8 picks bf16 (0) or int8 (1). Usage: te_test.py <te dir> <out.pt>"""
import os, sys, time, resource
sys.path.insert(0, '/c')
if os.environ.get('RISERS_TE_Q8', '1') != '0':
    import risers_flux_te_q8  # noqa: F401
import torch
from flux_action.models.text_encoder import Qwen3VLEmbedder
TASKS = ['put the banana in the bowl', 'open the drawer', 'pick up the red mug and place it on the plate',
         'close the microwave door', 'Put the marker in the cup.']
t = time.time(); e = Qwen3VLEmbedder(sys.argv[1]); load = time.time() - t
outs = [e.forward_bucketed(x).float() for x in TASKS]
torch.save(outs, sys.argv[2])
print(f'load {load:.0f}s, peak RSS {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.1f} GB, shapes {[tuple(o.shape) for o in outs]}')
if len(sys.argv) > 3:
    ref = torch.load(sys.argv[3])
    for x, a, b in zip(TASKS, outs, ref):
        cos = torch.nn.functional.cosine_similarity(a.flatten(), b.flatten(), dim=0).item()
        print(f'{x!r}: relative diff {((a - b).norm() / b.norm()).item():.4f}, cosine {cos:.5f}')

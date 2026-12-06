"""v3 bf16 vs int8: GPU memory and actions on real-robot frames. Usage: meas.py bf16|q8 -> /q/out_<mode>.npz, prints a summary.
One process per mode, so each peak is clean. 8 inputs x 3 seeds, timed."""
import json, sys, time
import numpy as np, torch
from positronic.vendors.molmobot import policy as P
import risers_v3q8 as Q

mode = sys.argv[1]
if mode == 'q8':
    P._MmapCheckpointWrapper._load_checkpoint = Q.load_q8
t0 = time.monotonic()
import os
agent = P._MmapCheckpointWrapper(os.environ.get('CK', '/opt/molmobot/MolmoBot-Img-DROID'), num_flow_steps=3, states_mode='cross_attn')
torch.cuda.synchronize()
load_s = time.monotonic() - t0
after_load = torch.cuda.memory_allocated() / 2**30
torch.cuda.reset_peak_memory_stats()
fr = np.load('/q/frames.npz')
joints = np.array([0.0, -0.6, 0.0, -2.2, 0.0, 1.6, 0.8, 0.0], dtype=np.float32)
out, times = {}, []
for key in sorted(k for k in fr if k.startswith('ext_')):
    idx = key[4:]
    for seed in range(3):
        g = torch.Generator(device='cuda').manual_seed(seed)
        torch.cuda.synchronize(); t = time.monotonic()
        a = agent.get_action_chunk(images=[fr[f'ext_{idx}'], fr[f'wrist_{idx}']], task_description=str(fr[f'task_{idx}']),
                                   state=joints, generator=g)
        torch.cuda.synchronize(); times.append(time.monotonic() - t)
        out[f'{idx}_{seed}'] = np.asarray(a, dtype=np.float32)
np.savez(f'/q/out_{mode}{os.environ.get("TAG", "")}.npz', **out)
free, total = torch.cuda.mem_get_info()
print('RESULT', json.dumps({'mode': mode, 'load_s': round(load_s, 1), 'after_load_gib': round(after_load, 2),
      'peak_gib': round(torch.cuda.max_memory_allocated() / 2**30, 2), 'device_used_gib': round((total - free) / 2**30, 2),
      'first_call_s': round(times[0], 2), 'median_call_s': round(float(np.median(times[1:])), 3),
      'chunk_shape': list(next(iter(out.values())).shape)}), flush=True)

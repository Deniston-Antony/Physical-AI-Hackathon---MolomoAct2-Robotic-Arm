"""int8 vs bf16 actions on the same inputs and seeds, against bf16's own seed-to-seed spread."""
import numpy as np
b, q = np.load('out_bf16.npz'), np.load('out_q8.npz')
keys = sorted(b.files)
dq = [np.abs(q[k][:, :7] - b[k][:, :7]).mean() for k in keys]
inputs = sorted({k.rsplit('_', 1)[0] for k in keys})
spread = [np.abs(b[f'{i}_{s}'][:, :7] - b[f'{i}_{t}'][:, :7]).mean() for i in inputs for s in range(3) for t in range(s + 1, 3)]
grip = [np.abs(q[k][:, 7] - b[k][:, 7]).mean() for k in keys]
gs = [np.abs(b[f'{i}_{s}'][:, 7] - b[f'{i}_{t}'][:, 7]).mean() for i in inputs for s in range(3) for t in range(s + 1, 3)]
print(f'joints: int8 vs bf16 (same seed) mean {np.mean(dq):.4f} rad, max {np.max(dq):.4f}; bf16 seed spread mean {np.mean(spread):.4f}, max {np.max(spread):.4f}')
print(f'gripper: int8 vs bf16 {np.mean(grip):.4f}; bf16 seed spread {np.mean(gs):.4f}')
for i in inputs:
    print(i, 'int8-bf16', round(float(np.mean([np.abs(q[f"{i}_{s}"][:, :7] - b[f"{i}_{s}"][:, :7]).mean() for s in range(3)])), 4),
          'seed spread', round(float(np.mean([np.abs(b[f"{i}_{s}"][:, :7] - b[f"{i}_{t}"][:, :7]).mean() for s in range(3) for t in range(s+1, 3)])), 4))

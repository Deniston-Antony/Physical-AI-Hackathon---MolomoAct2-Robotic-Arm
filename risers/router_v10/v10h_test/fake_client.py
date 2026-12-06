"""The platform's client as v3's stack runs it, against the router on port 8000: 15 fps; each answer plays at most 12
actions (0.7667 s horizon), from the end of the previous chunk or from its arrival if later (the first from its
arrival); the next request goes 0.2 s before the chunk ends. The observation is a real-robot-like first request:
three 640x360 JPEG frames, robot_state.q / dq, grip, task. Prints and saves what it played.

Usage: python fake_client.py --seconds 20 --task 'Move the toy to the right' --dq 2e-3 --j4 -1.65 --out x.json
"""
import argparse
import asyncio
import io
import json
import time

import msgpack
import numpy as np
from PIL import Image
from websockets.asyncio.client import connect

p = argparse.ArgumentParser()
p.add_argument('--seconds', type=float, default=20)
p.add_argument('--task', default='Move the toy to the right')
p.add_argument('--dq', type=float, default=2e-3)
p.add_argument('--j4', type=float, default=-1.65)
p.add_argument('--size', default='640x360')
p.add_argument('--abrupt', action='store_true', help='close without end_session')
p.add_argument('--out', required=True)
args = p.parse_args()

FPS, HORIZON_ACTIONS, LEAD = 15.0, 12, 0.2
W, H = (int(x) for x in args.size.split('x'))
rng = np.random.default_rng(0)


def jpeg() -> bytes:
    b = io.BytesIO()
    Image.fromarray(rng.integers(0, 255, (H, W, 3), dtype=np.uint8)).save(b, 'JPEG', quality=60)
    return b.getvalue()


FRAMES = [jpeg() for _ in range(3)]


def arr(v):
    a = np.asarray(v, dtype='<f4')
    return {'__ndarray__': True, 'data': a.tobytes(), 'dtype': '<f4', 'shape': [len(v)]}


def request(sid: str, call: int) -> bytes:
    q = [-0.03, -0.27, -0.05, args.j4, -0.05, 1.58, 0.09]
    obs = {'call_id': call, 'call_timings': [], 'robot_state.q': arr(q), 'robot_state.dq': arr([args.dq] * 7),
           'grip': 0.0, 'task': args.task, 'descriptor': '', 'test.t': time.monotonic(),
           'image.exterior': {'__jpeg__': True, 'frames': [FRAMES[0]]},
           'image.exterior_2': {'__jpeg__': True, 'frames': [FRAMES[1]]},
           'image.wrist': {'__jpeg__': True, 'frames': [FRAMES[2]]}}
    return msgpack.packb({'session_id': sid, 'observation': obs}, use_bin_type=True)


async def main() -> None:
    played = []  # (play time, call, raw index, observation time)
    chunks = []  # (request time, answer time, start, actions in the answer, actions played)
    async with connect('ws://127.0.0.1:8000/api/v1/session', compression=None, max_size=None, ping_interval=None,
                       open_timeout=30) as ws:
        while True:
            msg = msgpack.unpackb(await ws.recv(), raw=False)
            if msg.get('status') == 'ready':
                sid = msg['session_id']
                break
        t0 = time.monotonic()
        chunk_end = None
        call = 0
        while True:
            t_req = time.monotonic()
            await ws.send(request(sid, call))
            call += 1
            answer = msgpack.unpackb(await ws.recv(), raw=False)
            t_ans = time.monotonic()
            if 'result' not in answer:
                raise SystemExit(f'not an answer: {answer}')
            cmds = answer['result']
            start = t_ans if chunk_end is None else max(t_ans, chunk_end)
            n = min(HORIZON_ACTIONS, len(cmds))
            for i in range(n):
                c, raw, t_obs = cmds[i]['robot_command']['positions']
                played.append((start + i / FPS, int(c), int(raw), t_obs))
            chunks.append((t_req, t_ans, start, len(cmds), n))
            chunk_end = start + n / FPS
            if chunk_end - t0 > args.seconds:
                break
            await asyncio.sleep(max(0.0, chunk_end - LEAD - time.monotonic()))
        await asyncio.sleep(max(0.0, chunk_end - time.monotonic()))
        ack = None
        if not args.abrupt:
            await ws.send(msgpack.packb({'session_id': sid, 'end_session': True}, use_bin_type=True))
            ack = msgpack.unpackb(await asyncio.wait_for(ws.recv(), 10), raw=False)
    # what the arm did
    times = np.array([x[0] for x in played])
    gaps = np.diff(times)
    stall = gaps[gaps > 1.5 / FPS] - 1 / FPS
    span = times[-1] - times[0] + 1 / FPS
    late = [x[0] - (x[3] + x[2] / FPS) for x in played if x[1] >= 2]
    firsts = [played[sum(c[4] for c in chunks[:k])][2] for k in range(1, len(chunks))]
    summary = {
        'seconds': round(span, 2), 'actions played': len(played), 'actions per second': round(len(played) / span, 2),
        'stalls': int(len(stall)), 'stalled seconds': round(float(stall.sum()), 2),
        'answer wait median s': round(float(np.median([c[1] - c[0] for c in chunks[1:]])), 3),
        'action timing error (later plans) median s': round(float(np.median(late)), 3) if late else None,
        'action timing error max |s|': round(float(np.max(np.abs(late))), 3) if late else None,
        'first raw action of later chunks': dict(sorted({k: firsts.count(k) for k in set(firsts)}.items())),
        'calls seen': max(x[1] for x in played), 'end ack': ack,
    }
    print(json.dumps(summary))
    json.dump({'summary': summary, 'played': played, 'chunks': chunks}, open(args.out, 'w'))


asyncio.run(main())

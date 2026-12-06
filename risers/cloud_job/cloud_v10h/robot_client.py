"""The platform's client as v3's stack runs it (15 fps; each answer plays at most 12 actions, from the end of the
previous chunk or from its arrival if later, the first from its arrival; the next request 0.2 s before the chunk
ends), against the router in the image. With --replay, each request carries the real robot's frames (640x360 JPEG),
joints, joint speeds and grip from the moment of the recorded episode (4 Dec, 5 Hz) that the session has reached;
without it, synthetic frames and a still arm (a simulator-like session). Saves what it played.

Usage: python robot_client.py --host <router IP> --replay replay_2.npz --seconds 120 --out s1.json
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
p.add_argument('--host', required=True)
p.add_argument('--port', type=int, default=8000)
p.add_argument('--replay')
p.add_argument('--task')
p.add_argument('--seconds', type=float, default=20)
p.add_argument('--dq', type=float, default=0.0)
p.add_argument('--j4', type=float, default=-1.65)
p.add_argument('--size', default='640x360')
p.add_argument('--out', required=True)
args = p.parse_args()

FPS, HORIZON_ACTIONS, LEAD = 15.0, 12, 0.2
CAMS = ('image.exterior', 'image.exterior_2', 'image.wrist')

if args.replay:
    R = np.load(args.replay)
    TASK = args.task or str(R['task'])
    FRAMES = {c: [R[c + '.bytes'][a:b].tobytes() for a, b in zip(R[c + '.offsets'][:-1], R[c + '.offsets'][1:])]
              for c in CAMS}
    STEPS = len(R['q'])
else:
    W, H = (int(x) for x in args.size.split('x'))
    rng = np.random.default_rng(0)

    def jpeg() -> bytes:
        b = io.BytesIO()
        Image.fromarray(rng.integers(0, 255, (H, W, 3), dtype=np.uint8)).save(b, 'JPEG', quality=90)
        return b.getvalue()

    TASK = args.task or 'Put the marker in the glass'
    SYNTH = [jpeg() for _ in CAMS]


def arr(v, dtype='<f4'):
    """positronic's wire form of a numpy array (positronic_model_server.serialization.pack): bytes keys."""
    a = np.asarray(v, dtype=dtype)
    return {b'__ndarray__': True, b'data': a.tobytes(), b'dtype': a.dtype.str, b'shape': list(a.shape)}


def unhook(obj):
    """positronic's msgpack object hook for arrays (serialization.unpack); other mappings stay as they are."""
    if b'__ndarray__' in obj:
        return np.ndarray(buffer=obj[b'data'], dtype=np.dtype(obj[b'dtype']), shape=tuple(obj[b'shape']))
    return obj


def observation(elapsed: float, call: int) -> dict:
    if args.replay:
        k = min(int(elapsed * 5.0), STEPS - 1)
        q, dq, grip = R['q'][k], R['dq'][k], float(R['grip'][k])
        frames = [FRAMES[c][k] for c in CAMS]
    else:
        q, dq, grip = [-0.03, -0.27, -0.05, args.j4, -0.05, 1.58, 0.09], [args.dq] * 7, 0.0
        frames = SYNTH
    obs = {'call_id': call, 'call_timings': [], 'robot_state.q': arr(q), 'robot_state.dq': arr(dq), 'grip': grip,
           'task': TASK, 'descriptor': ''}
    for c, f in zip(CAMS, frames):
        obs[c] = {b'__jpeg__': True, b'frames': [f], b'ndim': 3}  # serialization.encode_jpeg of one frame
    return obs


def joints(cmd):
    """The 7 joint targets of one served command, wherever the wire put them (an ndarray mapping or a list)."""
    def find(v, depth=0):
        if depth > 6:
            return None
        if isinstance(v, dict):
            for k, x in v.items():
                key = k.decode() if isinstance(k, bytes) else k
                if key == 'positions':
                    if isinstance(x, np.ndarray):
                        return x.astype(float).reshape(-1).tolist()
                    if isinstance(x, (list, tuple)):
                        return [float(y) for y in x]
                found = find(x, depth + 1)
                if found is not None:
                    return found
        return None
    return find(cmd)


async def main() -> None:
    played = []  # (play time, joints, grip)
    chunks = []  # (request time, answer time, start, actions in answer, actions played)
    async with connect(f'ws://{args.host}:{args.port}/api/v1/session', compression=None, max_size=None,
                       ping_interval=None, open_timeout=60) as ws:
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
            await ws.send(msgpack.packb({'session_id': sid, 'observation': observation(t_req - t0, call)},
                                        use_bin_type=True))
            call += 1
            answer = msgpack.unpackb(await asyncio.wait_for(ws.recv(), 60), raw=False, object_hook=unhook)
            t_ans = time.monotonic()
            if 'result' not in answer:
                raise SystemExit(f'not an answer after {call} calls: {str(answer)[:300]}')
            cmds = answer['result']
            start = t_ans if chunk_end is None else max(t_ans, chunk_end)
            n = min(HORIZON_ACTIONS, len(cmds))
            for i in range(n):
                played.append((start + i / FPS, joints(cmds[i]), cmds[i].get('target_grip')))
            chunks.append((t_req - t0, t_ans - t0, start - t0, len(cmds), n))
            chunk_end = start + n / FPS
            if chunk_end - t0 > args.seconds:
                break
            await asyncio.sleep(max(0.0, chunk_end - LEAD - time.monotonic()))
        await asyncio.sleep(max(0.0, chunk_end - time.monotonic()))
        await ws.send(msgpack.packb({'session_id': sid, 'end_session': True}, use_bin_type=True))
        ack = msgpack.unpackb(await asyncio.wait_for(ws.recv(), 30), raw=False)
    times = np.array([x[0] for x in played])
    gaps = np.diff(times)
    stall = gaps[gaps > 1.5 / FPS] - 1 / FPS
    span = times[-1] - times[0] + 1 / FPS
    # joint target jump at each chunk boundary, vs the largest step inside chunks
    q = [x[1] for x in played]
    ends = np.cumsum([c[4] for c in chunks])[:-1]
    jumps = [float(np.abs(np.subtract(q[e], q[e - 1])).max()) for e in ends if q[e] is not None and q[e - 1] is not None]
    inner = [float(np.abs(np.subtract(q[i], q[i - 1])).max()) for i in range(1, len(q))
             if i not in set(ends) and q[i] is not None and q[i - 1] is not None]
    summary = {
        'task': TASK, 'seconds': round(float(span), 2), 'calls': call, 'actions played': len(played),
        'actions per second': round(len(played) / float(span), 2), 'stalls': int(len(stall)),
        'stalled seconds': round(float(stall.sum()), 2),
        'answer wait median s': round(float(np.median([c[1] - c[0] for c in chunks[1:]])), 3) if len(chunks) > 1 else None,
        'first answer s': round(chunks[0][1] - chunks[0][0], 2), 'answer lengths': sorted({c[3] for c in chunks}),
        'boundary jump median rad': round(float(np.median(jumps)), 4) if jumps else None,
        'boundary jump max rad': round(float(np.max(jumps)), 4) if jumps else None,
        'in-chunk step median rad': round(float(np.median(inner)), 4) if inner else None,
        'joints read': sum(x is not None for x in q), 'end ack': bool(ack.get('end_session')),
    }
    print(json.dumps(summary), flush=True)
    json.dump({'summary': summary, 'chunks': chunks, 'played': played}, open(args.out, 'w'))


asyncio.run(main())

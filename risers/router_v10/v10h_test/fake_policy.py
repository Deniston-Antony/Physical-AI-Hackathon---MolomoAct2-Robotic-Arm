"""A stand-in policy server for the local test of the router (v10h): positronic's session protocol (v2) on plain
asyncio, with the router's own websocket frame code.

--kind flux answers as FLUX's droid_retry_1step does for a task not worded 'pick': the first call of a session gives
raw actions 0..26 (the last 5 of 32 dropped), each later call raw actions 5..31 (the first 5 dropped), after --delay
seconds (one call at a time, as positronic's server). Each action carries (call number, raw index, observation time)
so the client can check what it played and when. --kind v3 / pi05 answer 12 actions at once.

Usage: python fake_policy.py --front <router front.py> --port 8002 --kind flux --delay 0.53
"""
import argparse
import asyncio
import base64
import hashlib
import importlib.util
import random
import struct
import uuid

import msgpack

p = argparse.ArgumentParser()
p.add_argument('--front', required=True)
p.add_argument('--port', type=int, required=True)
p.add_argument('--kind', required=True)
p.add_argument('--delay', type=float, default=0.0)
p.add_argument('--jitter', type=float, default=0.0)
args = p.parse_args()

spec = importlib.util.spec_from_file_location('front', args.front)
front = importlib.util.module_from_spec(spec)
spec.loader.exec_module(front)
LOCK = asyncio.Lock()  # one inference at a time, as positronic's server


def header(head: bytes, name: bytes) -> str:
    for line in head.split(b'\r\n'):
        if line.lower().startswith(name + b':'):
            return line.split(b':', 1)[1].strip().decode()
    return ''


async def send(w, obj) -> None:
    w.write(front.make_frame(True, 0x2, msgpack.packb(obj, use_bin_type=True), masked=False))
    await w.drain()


async def handle(r: asyncio.StreamReader, w: asyncio.StreamWriter) -> None:
    try:
        head = await r.readuntil(b'\r\n\r\n')
    except (asyncio.IncompleteReadError, ConnectionError):
        w.close()
        return
    path = head.split(b'\r\n', 1)[0].decode().split()[1]
    if path.startswith('/api/v1/keepalive'):
        body = b'{"alive_seconds": null}'
        w.write(b'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: %d\r\nConnection: close\r\n\r\n'
                % len(body) + body)
        await w.drain()
        w.close()
        return
    key = header(head, b'sec-websocket-key')
    accept = base64.b64encode(hashlib.sha1((key + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest()).decode()
    w.write(f'HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
            f'Sec-WebSocket-Accept: {accept}\r\n\r\n'.encode())
    sid = uuid.uuid4().hex
    await send(w, {'status': 'ready', 'protocol_version': 2, 'meta': {'kind': args.kind}, 'session_id': sid})
    calls = 0
    try:
        while True:
            controls: list = []
            op, payload = await front.read_message(r, controls)
            for c in controls:
                if c.op == 0x9:
                    w.write(front.make_frame(True, 0xA, c.payload, masked=False))
                elif c.op == 0x8:
                    w.write(front.make_frame(True, 0x8, struct.pack('>H', 1000), masked=False))
                    await w.drain()
                    print(f'{args.kind}: session {sid[:8]} closed after {calls} calls', flush=True)
                    return
            req = msgpack.unpackb(payload, raw=False)
            if req.get('session_id') != sid:
                await send(w, {'error': 'The session ID does not belong to this connection'})
                continue
            if req.get('end_session') is True:
                await send(w, {'session_id': sid, 'end_session': True})
                print(f'{args.kind}: session {sid[:8]} ended after {calls} calls', flush=True)
                continue
            obs = req['observation']
            t_obs = float(obs.get('test.t', 0.0))
            async with LOCK:
                calls += 1
                if args.kind == 'flux':
                    await asyncio.sleep(args.delay + random.uniform(-args.jitter, args.jitter))
                    raw = range(0, 27) if calls == 1 else range(5, 32)
                else:
                    raw = range(0, 12)
            result = [{'robot_command': {'type': 'joint_pos', 'positions': [float(calls), float(i), t_obs]},
                       'target_grip': 0.0} for i in raw]
            await send(w, {'result': result, 'timing': {'infer': args.delay}})
    except (asyncio.IncompleteReadError, ConnectionError):
        print(f'{args.kind}: session {sid[:8]} dropped after {calls} calls', flush=True)
    finally:
        w.close()


async def main() -> None:
    server = await asyncio.start_server(handle, '127.0.0.1', args.port)
    async with server:
        await server.serve_forever()


asyncio.run(main())

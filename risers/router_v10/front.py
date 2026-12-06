"""The Risers router v10: one policy image, THREE models, all loaded, chosen per session (per episode) (user's go-ahead
2026-12-03: "go ahead with building the three-model image").

v10 (on v9.2): FLUX 3 Action (8-bit, as in v8) joins v3 and pi0.5, so each part of the competition gets the model that
did best on it on the board: MolmoSpaces tasks of a skill v3 learned -> v3 (as v9.2); other MolmoSpaces tasks -> pi0.5
(as v9.2); RoboLab -> FLUX (as v8: RL std 0.62 vs pi0.5 0.47); the real robot (descriptor '') -> pi0.5 (our 2 Dec
real-robot test of v9.2, 3 of 8; ROUTER_REAL=flux switches it). To fit the 24 GB slice and the 55 GB image, the
weights ship and load in 8 bits: v3's LLM blocks (risers/risers_v3q8.py, model_q8.pt), pi0.5's Gemma layers
(risers/risers_pi05q8.py, params_q8.safetensors; JAX on the exact-size 'platform' allocator), FLUX's text encoder on
the CPU (flux3_v3rules/risers_flux_te_q8.py). pi0.5's positronic tree moved to /pi05pos, so FLUX's v8 tree is
/positronic again. Every session still runs v3's client stack (v3's own ready message), as in v9.

v10h (on v10g; user 2026-12-05: "go ahead and build v10h ... and submit it to the competition"): the real robot's
FLUX sessions stop waiting. The client runs v3's stack: it plays 12 actions (0.8 s) of each answer and sends the next
request 0.2 s before they end, but a FLUX call takes about 0.53 s, so on the robot (v10g, 4 Dec) the arm stood still
about 0.33 s after every chunk: about 37 s of each 120 s episode. Now each request after the first is answered at
once from FLUX's last plan (32 actions, of which the client played 12) from the action due when the answer starts to
play, while its observation goes to FLUX for the next plan (PrefetchRelay). Only sessions that v10g routes to FLUX as
the real robot (arm not at rest), and not tasks worded 'pick ...' (FLUX's stop-and-think rules); every simulator
session runs exactly as in v10g. ROUTER_PREFETCH=0 gives v10g.

v9.1 notes (pi0.5 = the model called 'FLUX' in the v9 text below):

v9 (on v8): pi0.5 DROID (openpi pi05_droid_jointpos, the public checkpoint of positro/pi05-droid) takes the
place of FLUX. Below, 'FLUX' and the key 'flux' name this second model. v3 keeps the same tasks as in v8; every
other task goes to pi0.5: the rest of MolmoSpaces, RoboLab, and the real robot (descriptor ''). Every session
gets v3's own ready message, so every session runs v3's client stack (15 fps, 0.7667 s chunks, 0.2 s lead,
640x640 bound). pi05_server.py drops the first pi0.5 actions that this lead makes stale.

v8 (on v7): the rig and the skill decide. v7 sent every MolmoSpaces task to v3; on the board (30 Nov) v3 solved
11 of 14 pick-and-place tasks of the MolmoSpaces lab set but 1 of the 41 others (slides, take-outs, drawers,
flips), which FLUX solves more often. Now a MolmoSpaces session goes to v3 only for a skill v3 learned
(route_rule.v3_skill: the MolmoSpaces standard wordings, or a pick-and-place of one object into, onto or next to
another object, as read by v3's own rewording, v3_steps.py), and to FLUX otherwise. RoboLab, the real robot
(descriptor '') and any other named rig go to FLUX. A request with no descriptor falls back to v6's rules.

v7 (on v6): the rig descriptor decides first. positronic puts `descriptor` (the embodiment the observation came
from; docs/connect-your-model.md: "lets a multi-embodiment policy adapt to the current robot") in every
observation: 'remote.molmo_spaces.droid' -> v3 (trained in MolmoSpaces), 'remote.robolab.droid' -> FLUX. Any
other or missing descriptor falls back to v6's rules (wording, then frame size). v6 alone could not tell the
MolmoSpaces lab set from RoboLab: both arrive at 640x360 with the same wordings. ROUTER_DESCRIPTOR=0 turns it off.

v6 (on v5): the simulator decides, not only the wording. MolmoSpaces renders its cameras at 624x352, below FLUX's
640x360 bound, so its frames arrive at that size; RoboLab and the real robot (1280x720) arrive shrunk to 640x360. A
session whose frames are all below the bound goes to v3, so MolmoSpaces tasks of any wording (its lab set) run on the
model trained in MolmoSpaces. Every routing decision is logged (model, reason, frame sizes, task).
ROUTER_SIZE_RULE=0 routes by wording only (as v5); ROUTER_DESCRIBE=1 logs the layout of each first request.

Port 8000 (the platform's) is this front. At boot it starts v3 (MolmoBot-Img, port 8001) and FLUX 3 Action in 8-bit
(port 8002) side by side on the one GPU. A session (one episode) always opens on v3: the front passes the client's
websocket handshake and v3's answers through, except v3's ready message: once FLUX is ready, the client gets FLUX's
ready message instead (captured once from a FLUX session, with v3's session ID put in), so every session runs FLUX's
client stack (2.2 s chunks, 0.35 s lead) whichever model serves it. The front reads the task of the first request:
  - a MolmoSpaces wording (route_rule.is_molmospaces): the session stays on v3, byte for byte;
  - any other wording (RoboLab, the real robot): the front opens a FLUX session with the same handshake, closes the
    v3 session, and relays the rest of the episode to FLUX, swapping the two session IDs in each message.
Both models stay loaded, so a choice never waits for a model to start, and sessions of both kinds run at once.
FLUX is served with its own preset (flux3_v3rules `droid_retry_1step`, ROUTER_FLUX_PRESET).

The front negotiates no websocket extension (it drops Sec-WebSocket-Extensions), so frames are plain and an ID swap
keeps their length. Standard library only.
"""
import ast
import asyncio
import os
import signal
import struct
import sys
import time
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from route_rule import is_molmospaces, v3_skill  # noqa: E402

FRONT_PORT, V3_PORT, FLUX_PORT, PI05_PORT = 8000, 8001, 8002, 8004
REAL_MODEL = os.environ.get('ROUTER_REAL', 'pi05')  # the model of the real robot (descriptor '')
KEEPALIVE = '/api/v1/keepalive'
START_LIMIT_S = 1500  # the longest a model may take to answer its first keepalive
FLUX_READY_S = 120  # the longest a FLUX session may take to send its ready message
SIZE_BOUND = (640, 360)  # FLUX's TransformImages bound (BOUND mode only shrinks)
SIZE_RULE = os.environ.get('ROUTER_SIZE_RULE', '1') != '0'  # 0: route by wording only, as v5
DESCRIPTOR_RULE = os.environ.get('ROUTER_DESCRIPTOR', '1') != '0'  # 0: v6's routing
# v10d: the board sends descriptor '' for MolmoSpaces and RoboLab sessions too (seen 2 Dec 17:34 UTC on, every session
# of v10c on 3 Dec), so '' no longer means the real robot. 1 restores v10c's reading ('' -> REAL_MODEL).
EMPTY_IS_REAL = os.environ.get('ROUTER_EMPTY_IS_REAL', '0') == '1'
# v10e: with no rig, every 640x360 session (MolmoSpaces lab, RoboLab, the real robot) goes to this model. Board 3 Dec on
# that pool: pi0.5 67 successes (v10c) vs FLUX 43 (v10d). ROUTER_WIDE=flux restores v10d.
WIDE_MODEL = os.environ.get('ROUTER_WIDE', 'pi05')
# v10f: RoboLab standard starts every episode at the DROID home pose (joint 4 = -2.51); RoboLab lab, MolmoSpaces lab and
# the real robot start near the lab pose (joint 4 -1.58 to -1.71). Board 3-4 Dec on RoboLab standard: FLUX 0.593 vs
# pi0.5 0.518. So a 640x360 session whose first joint 4 is below this goes to HOME_MODEL. ROUTER_HOME=off gives v10e.
HOME_J4 = float(os.environ.get('ROUTER_HOME_J4', '-2.1'))
HOME_MODEL = os.environ.get('ROUTER_HOME', 'flux')
# v10g: the real robot. Its first request carries sensor noise in robot_state.dq: over all 1,983 states before the
# first command of our 8 real-robot episodes (2 Dec) the largest |dq| of a state was never below 3.7e-4 rad/s. The
# simulators sit still: over 1,351 such states of the four v10e board sets it was at most 1.65e-5 (MolmoSpaces lab),
# 2.1e-7 (MolmoSpaces standard) and 0 (RoboLab). A no-rig session at 640x360 whose largest |dq| is above MOVING_DQ
# goes to MOVING_MODEL. PhAIL real-robot board (2 Dec, 120 s cap): FLUX 55%, pi0.5 49%. ROUTER_MOVING=off gives v10f.
MOVING_DQ = float(os.environ.get('ROUTER_MOVING_DQ', '1e-4'))
MOVING_MODEL = os.environ.get('ROUTER_MOVING', 'flux')
REAL_REASON = 'no rig, arm not at rest'  # the start of the reason of the real robot's route
# v10h: answer the real robot's FLUX requests from FLUX's last plan (PrefetchRelay). The client's lead (v3's stack:
# the next request goes 0.2 s before the end of a chunk), FLUX's frame rate, and the raw actions that FLUX's preset
# (droid_retry_1step: hybrid, lead_actions=5) drops from the start of each later chunk of a task not worded 'pick'.
PREFETCH = os.environ.get('ROUTER_PREFETCH', '1') != '0'
PREFETCH_LEAD_S = float(os.environ.get('ROUTER_PREFETCH_LEAD', '0.2'))
PREFETCH_DROP = int(os.environ.get('ROUTER_PREFETCH_DROP', '5'))
PREFETCH_FPS = 15.0
PREFETCH_WAIT_S = float(os.environ.get('ROUTER_PREFETCH_WAIT', '5'))  # the longest a request waits for a plan
V3_RIGS = ('remote.molmo_spaces.',)  # MolmoSpaces, every set
FLUX_RIGS = ('remote.robolab.',)

V3_ENV = {
    'PYTHONPATH': ':'.join(f'/v3/positronic/{p}' for p in ('', 'client', 'wire', 'model_server', 'vocabulary', 'evals'))
    + ':/opt/molmobot:/router/risers',
    'VIRTUAL_ENV': '/v3/positronic/.venv',
    'UV_PROJECT_ENVIRONMENT': '/v3/positronic/.venv',
    'HF_HOME': '/opt/hf',
    'PYTORCH_CUDA_ALLOC_CONF': 'expandable_segments:True',
}
V3_CMD = [
    '/v3/positronic/.venv/bin/python', '/router/risers/v3_q8_server.py', 'droid_half_overlap',
    '--model.checkpoint_dir=/opt/molmobot/MolmoBot-Img-DROID', '--model.camera=left',
    '--pipeline.horizon_sec=0.7667', '--model.num_flow_steps=3', '--model.still_calls=3',
    '--model.reword_tasks=True', '--model.split_tasks=True', '--model.miss_deeper_m=0.02',
    '--model.close_push_after=6',
    f'--websocket.served_address.port={V3_PORT}',
]
PI05_ENV = {
    'PYTHONPATH': ':'.join(f'/pi05pos/{p}' for p in ('', 'client', 'wire', 'model_server', 'vocabulary', 'evals'))
    + ':/openpi:/router/risers',
    'UV_PROJECT_ENVIRONMENT': '/.venv',
    'VIRTUAL_ENV': '/pi05pos/.venv',
    'OPENPI_DATA_HOME': '/opt/positronic/openpi-data',
    'XLA_PYTHON_CLIENT_PREALLOCATE': 'false',
    'XLA_PYTHON_CLIENT_ALLOCATOR': os.environ.get('ROUTER_PI05_ALLOCATOR', 'platform'),
    'RISERS_PI05_Q8': '1',
}
PI05_CMD = [
    '/pi05pos/.venv/bin/python', '/router/pi05_server.py', 'droid_jointpos_lead',
    '--model.checkpoints_dir=/opt/positronic/checkpoints/pi05_droid_jointpos',
    f'--websocket.served_address.port={PI05_PORT}',
]
FLUX_ENV: dict[str, str] = {}
FLUX_CMD = [
    '/positronic/.venv/bin/python', '-m', 'positronic.vendors.flux3_v3rules.server', os.environ.get('ROUTER_FLUX_PRESET', 'droid_retry_1step'),
    '--model.model.flux_python=/opt/flux-action/.venv/bin/python',
    f'--model.model.checkpoint={os.environ.get("FLUX_POLICY_REPO", "")}',
    f'--model.model.revision={os.environ.get("FLUX_POLICY_REVISION", "")}',
    f'--model.model.subfolder={os.environ.get("FLUX_POLICY_SUBFOLDER", "")}',
    '--model.model.text_encode=cpu',
    f'--model.model.slice_mib={os.environ.get("ROUTER_FLUX_SLICE_MIB", "12000")}',
    f'--websocket.served_address.port={FLUX_PORT}',
]
BACKENDS = {  # name: (command, environment, port, working folder)
    'v3': (V3_CMD, V3_ENV, V3_PORT, '/v3/positronic'),
    'pi05': (PI05_CMD, PI05_ENV, PI05_PORT, '/pi05pos'),
    'flux': (FLUX_CMD, FLUX_ENV, FLUX_PORT, '/positronic'),
}


def say(msg: str) -> None:
    print(f'{time.strftime("%H:%M:%S")} [router] {msg}', flush=True)


# --- msgpack: just enough to read a session's task and ID ------------------------------------------------------


class _Ext:
    """An ext or bin value. The front keeps only short ones (numpy's field names, a shape), never image data."""

    __slots__ = ('size', 'data', 'head')

    def __init__(self, b: bytes = b'', i: int = 0, n: int = 0) -> None:
        self.size, self.data = n, bytes(b[i:i + n]) if n <= 64 else None
        self.head = bytes(b[i:i + min(n, 4096)])  # enough for a JPEG's size

    def __repr__(self) -> str:
        if self.data is None:
            size = jpeg_size(self.head)
            return f'<jpeg {size[1]}x{size[0]}>' if size else f'<{self.size} bytes>'
        text = self.data.decode('latin-1')
        return text if self.data.isascii() and text.isprintable() else self.data.hex()

    def __hash__(self) -> int:
        return hash((self.size, self.data))

    def __eq__(self, other) -> bool:
        return isinstance(other, _Ext) and (self.size, self.data) == (other.size, other.data)


def _unpack(b: bytes, i: int = 0):  # noqa: C901 - one branch per msgpack type
    t = b[i]
    i += 1
    if t <= 0x7F:
        return t, i
    if t >= 0xE0:
        return t - 0x100, i
    if 0x80 <= t <= 0x8F:
        return _map(b, i, t & 0x0F)
    if 0x90 <= t <= 0x9F:
        return _arr(b, i, t & 0x0F)
    if 0xA0 <= t <= 0xBF:
        n = t & 0x1F
        return b[i:i + n].decode('utf-8', 'replace'), i + n
    simple = {0xC0: None, 0xC2: False, 0xC3: True}
    if t in simple:
        return simple[t], i
    sizes = {0xC4: 1, 0xC5: 2, 0xC6: 4}  # bin
    if t in sizes:
        n = int.from_bytes(b[i:i + sizes[t]], 'big')
        i += sizes[t]
        return _Ext(b, i, n), i + n
    sizes = {0xC7: 1, 0xC8: 2, 0xC9: 4}  # ext
    if t in sizes:
        n = int.from_bytes(b[i:i + sizes[t]], 'big')
        i += sizes[t] + 1
        return _Ext(b, i, n), i + n
    fixed = {0xD4: 1, 0xD5: 2, 0xD6: 4, 0xD7: 8, 0xD8: 16}  # fixext
    if t in fixed:
        return _Ext(b, i + 1, fixed[t]), i + 1 + fixed[t]
    if t == 0xCA:
        return struct.unpack('>f', b[i:i + 4])[0], i + 4
    if t == 0xCB:
        return struct.unpack('>d', b[i:i + 8])[0], i + 8
    ints = {0xCC: ('>B', 1), 0xCD: ('>H', 2), 0xCE: ('>I', 4), 0xCF: ('>Q', 8),
            0xD0: ('>b', 1), 0xD1: ('>h', 2), 0xD2: ('>i', 4), 0xD3: ('>q', 8)}
    if t in ints:
        fmt, n = ints[t]
        return struct.unpack(fmt, b[i:i + n])[0], i + n
    sizes = {0xD9: 1, 0xDA: 2, 0xDB: 4}  # str
    if t in sizes:
        n = int.from_bytes(b[i:i + sizes[t]], 'big')
        i += sizes[t]
        return b[i:i + n].decode('utf-8', 'replace'), i + n
    if t in (0xDC, 0xDD):
        k = 2 if t == 0xDC else 4
        return _arr(b, i + k, int.from_bytes(b[i:i + k], 'big'))
    if t in (0xDE, 0xDF):
        k = 2 if t == 0xDE else 4
        return _map(b, i + k, int.from_bytes(b[i:i + k], 'big'))
    raise ValueError(f'msgpack type {t:#x}')


def _arr(b: bytes, i: int, n: int):
    out = []
    for _ in range(n):
        v, i = _unpack(b, i)
        out.append(v)
    return out, i


def _map(b: bytes, i: int, n: int):
    out = {}
    for _ in range(n):
        k, i = _unpack(b, i)
        v, i = _unpack(b, i)
        out[k if isinstance(k, (str, int, float, bool)) or k is None else repr(k)] = v
    return out, i


def unpack(b: bytes):
    return _unpack(b, 0)[0]


def _count(b: bytes, i: int, kind: str) -> tuple[int, int] | None:
    """(item count, offset of the first item) of the msgpack map or array that starts at b[i], or None."""
    t = b[i]
    small, n16, n32 = (0x80, 0xDE, 0xDF) if kind == 'map' else (0x90, 0xDC, 0xDD)
    if small <= t <= small + 0x0F:
        return t & 0x0F, i + 1
    if t == n16:
        return int.from_bytes(b[i + 1:i + 3], 'big'), i + 3
    if t == n32:
        return int.from_bytes(b[i + 1:i + 5], 'big'), i + 5
    return None


def result_spans(payload: bytes) -> tuple[int, int, list[tuple[int, int]]] | None:
    """Where an answer keeps its `result` list: (start, end, the byte span of each action), or None."""
    head = _count(payload, 0, 'map') if payload else None
    if head is None:
        return None
    n, i = head
    for _ in range(n):
        key, i = _unpack(payload, i)
        if key != 'result':
            _, i = _unpack(payload, i)
            continue
        items = _count(payload, i, 'array')
        if items is None:
            return None
        start = i
        count, i = items
        spans = []
        for _ in range(count):
            s = i
            _, i = _unpack(payload, i)
            spans.append((s, i))
        return start, i, spans
    return None


def array_head(n: int) -> bytes:
    if n < 16:
        return bytes([0x90 | n])
    if n < 1 << 16:
        return b'\xdc' + n.to_bytes(2, 'big')
    return b'\xdd' + n.to_bytes(4, 'big')


def find_task(value) -> str | None:
    """The first string under a key named `task` (the client's observation keeps it there), anywhere in `value`."""
    if isinstance(value, dict):
        for k, v in value.items():
            if k == 'task' and isinstance(v, str):
                return v
        for v in value.values():
            if (t := find_task(v)) is not None:
                return t
    elif isinstance(value, list):
        for v in value:
            if (t := find_task(v)) is not None:
                return t
    return None


def find_descriptor(value) -> str | None:
    """The first string under a key named `descriptor` (the rig the observation came from), anywhere in `value`."""
    if isinstance(value, dict):
        for k, v in value.items():
            if k == 'descriptor' and isinstance(v, str):
                return v
        for v in value.values():
            if (t := find_descriptor(v)) is not None:
                return t
    elif isinstance(value, list):
        for v in value:
            if (t := find_descriptor(v)) is not None:
                return t
    return None


def find_vector(value, key: str, depth: int = 0) -> list[float] | None:
    """The first value under `key` (e.g. robot_state.q) as floats: a numpy array the client packs as {__ndarray__,
    data, dtype, shape}, or a plain list. None when there is none."""
    if depth > 8:
        return None
    if isinstance(value, dict):
        keys = {str(k): x for k, x in value.items()}
        q = keys.get(key)
        if isinstance(q, dict):
            qk = {str(k): x for k, x in q.items()}
            data, dtype = qk.get('data'), qk.get('dtype')
            raw = data.data if isinstance(data, _Ext) else data if isinstance(data, (bytes, bytearray)) else None
            if raw and dtype in ('<f4', '<f8') and len(raw) % (4 if dtype == '<f4' else 8) == 0:
                n = len(raw) // (4 if dtype == '<f4' else 8)
                return list(struct.unpack(('<%df' if dtype == '<f4' else '<%dd') % n, raw))
        elif isinstance(q, list) and all(isinstance(x, (int, float)) for x in q):
            return [float(x) for x in q]
        for v in keys.values():
            if (t := find_vector(v, key, depth + 1)) is not None:
                return t
    elif isinstance(value, list):
        for v in value:
            if isinstance(v, (dict, list)) and (t := find_vector(v, key, depth + 1)) is not None:
                return t
    return None


def find_joints(value) -> list[float] | None:
    """robot_state.q of the first request."""
    return find_vector(value, 'robot_state.q')


def choose_route(msg, task: str | None, sizes: list[tuple[int, int]]) -> tuple[str, str]:
    """(model, reason) for a session from its first request. Order: a named rig (v7-v10c), then, with no rig: an arm
    that is not at rest (the real robot) -> MOVING_MODEL; MolmoSpaces by frame size or wording -> v3 for its skills,
    pi0.5 for the rest; the DROID home pose (RoboLab standard) -> HOME_MODEL; the rest (lab sets) -> WIDE_MODEL."""
    rig = find_descriptor(msg) if msg is not None else None
    by_rig = rig_choice(rig, task)
    if by_rig is not None:
        return by_rig
    by_size = SIZE_RULE and molmo_frames(sizes)
    try:
        dq = find_vector(msg, 'robot_state.dq') if msg is not None else None
        moving = max((abs(x) for x in dq), default=0.0) if dq else None
    except Exception as e:  # noqa: BLE001 - a rule error must not end the episode
        say(f'dq read failed ({e!r})')
        moving = None
    shown_dq = 'none' if moving is None else f'{moving:.1e}'
    if MOVING_MODEL != 'off' and not by_size and moving is not None and moving > MOVING_DQ:
        return MOVING_MODEL, f'{REAL_REASON} (dq {shown_dq}): the real robot'
    worded = task is not None and is_molmospaces(task)
    if by_size or worded:
        try:
            skill = task is None or v3_skill(task)
        except Exception as e:  # noqa: BLE001 - a rule error must not end the episode
            say(f'v3_skill failed ({e!r}) on {task!r}')
            skill = True
        return ('v3' if skill else 'pi05'), (('image size' if by_size else 'wording')
                                             + (', v3 skill' if skill else ', other skill') + f', dq {shown_dq}')
    try:
        q = find_joints(msg) if msg is not None else None
    except Exception as e:  # noqa: BLE001 - a rule error must not end the episode
        say(f'find_joints failed ({e!r})')
        q = None
    if HOME_MODEL != 'off' and q is not None and len(q) >= 4 and q[3] < HOME_J4:
        return HOME_MODEL, f'no rig, 640x360, home pose (joint 4 {q[3]:.2f}, dq {shown_dq}): RoboLab standard'
    j4 = f'{q[3]:.2f}' if q is not None and len(q) >= 4 else 'none'
    return WIDE_MODEL, f'no rig, 640x360, joint 4 {j4}, dq {shown_dq}: lab sets'


def rig_choice(descriptor: str | None, task: str | None) -> tuple[str, str] | None:
    """(model, reason) from the rig and the skill of the task; None when the request names no rig (v6's rules decide)
    or the rule is off. MolmoSpaces: v3 for a skill v3 learned (route_rule.v3_skill), pi0.5 for the rest. RoboLab:
    FLUX. The real robot (descriptor '') and any other rig: REAL_MODEL (pi0.5)."""
    if not DESCRIPTOR_RULE or descriptor is None:
        return None
    if descriptor == '' and not EMPTY_IS_REAL:  # since 2 Dec ~17:30 UTC the board sends '' for the sims too
        return None
    if descriptor.startswith(V3_RIGS):
        try:
            skill = task is None or v3_skill(task)
        except Exception as e:  # a rule error must not end the episode: v7's choice
            say(f'v3_skill failed ({e!r}) on {task!r}')
            skill = True
        return ('v3', 'MolmoSpaces, v3 skill') if skill else ('pi05', 'MolmoSpaces, other skill')
    if descriptor.startswith(FLUX_RIGS):
        return 'flux', 'RoboLab'
    return REAL_MODEL, 'real robot' if descriptor == '' else 'other rig'


def image_sizes(value) -> list[tuple[int, int]]:
    """(width, height) of every camera frame in a decoded request: JPEG frames (the client compresses for FLUX's
    stack) or raw numpy images (H, W, 3)."""
    found: list[tuple[int, int]] = []

    def walk(v, depth: int = 0) -> None:
        if depth > 8:
            return
        if isinstance(v, dict):
            keys = {str(k): x for k, x in v.items()}
            if '__jpeg__' in keys:
                for frame in keys.get('frames') or []:
                    if isinstance(frame, _Ext) and (size := jpeg_size(frame.head)):
                        found.append((size[1], size[0]))
                return
            if '__ndarray__' in keys:
                shape = keys.get('shape')
                if isinstance(shape, list) and len(shape) >= 3 and shape[-1] == 3:
                    found.append((int(shape[-2]), int(shape[-3])))
                return
            for x in v.values():
                walk(x, depth + 1)
        elif isinstance(v, list):
            for x in v:
                walk(x, depth + 1)

    walk(value)
    return found


def molmo_frames(sizes: list[tuple[int, int]]) -> bool:
    """MolmoSpaces renders its cameras below FLUX's 640x360 bound (624x352), so they arrive at that size. RoboLab and
    the real robot (1280x720) arrive shrunk to exactly 640x360. So: every frame smaller than the bound is MolmoSpaces."""
    return bool(sizes) and all(w < SIZE_BOUND[0] and h < SIZE_BOUND[1] for w, h in sizes)


def describe(value, depth: int = 0) -> str:
    """A short picture of a decoded message for the log: keys, types and sizes, never the image data."""
    if depth > 6:
        return '…'
    if isinstance(value, dict):
        return '{' + ', '.join(f'{k}: {describe(v, depth + 1)}' for k, v in list(value.items())[:40]) + '}'
    if isinstance(value, list):
        if len(value) > 8 and all(isinstance(v, (int, float)) for v in value):
            return f'[{len(value)} numbers]'
        return '[' + ', '.join(describe(v, depth + 1) for v in value[:8]) + (', …' if len(value) > 8 else '') + ']'
    if isinstance(value, (bytes, bytearray)):
        size = jpeg_size(value)
        return f'jpeg {size[1]}x{size[0]}' if size else f'bytes[{len(value)}]'
    if isinstance(value, str):
        return repr(value[:60])
    if isinstance(value, float):
        return f'{value:.4g}'
    return repr(value)


def jpeg_size(b: bytes) -> tuple[int, int] | None:
    """(height, width) from a JPEG's start-of-frame marker, or None if `b` is not a JPEG."""
    if b[:2] != b'\xff\xd8':
        return None
    i = 2
    while i + 9 < len(b):
        if b[i] != 0xFF:
            return None
        marker, length = b[i + 1], int.from_bytes(b[i + 2:i + 4], 'big')
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            return int.from_bytes(b[i + 5:i + 7], 'big'), int.from_bytes(b[i + 7:i + 9], 'big')
        i += 2 + length
    return None


# --- websocket frames -----------------------------------------------------------------------------------------


class Frame:
    __slots__ = ('fin', 'op', 'payload', 'raw')

    def __init__(self, fin: bool, op: int, payload: bytes, raw: bytes):
        self.fin, self.op, self.payload, self.raw = fin, op, payload, raw


def _xor(data: bytes, mask: bytes) -> bytes:
    if not data:
        return data
    n = len(data)
    key = (mask * (n // 4 + 1))[:n]
    return (int.from_bytes(data, 'little') ^ int.from_bytes(key, 'little')).to_bytes(n, 'little')


async def read_frame(r: asyncio.StreamReader) -> Frame:
    head = await r.readexactly(2)
    fin, op = bool(head[0] & 0x80), head[0] & 0x0F
    if head[0] & 0x70:
        raise ValueError('a websocket extension is in use')
    masked, n = bool(head[1] & 0x80), head[1] & 0x7F
    ext = b''
    if n == 126:
        ext = await r.readexactly(2)
        n = int.from_bytes(ext, 'big')
    elif n == 127:
        ext = await r.readexactly(8)
        n = int.from_bytes(ext, 'big')
    mask = await r.readexactly(4) if masked else b''
    body = await r.readexactly(n)
    payload = _xor(body, mask) if masked else body
    return Frame(fin, op, payload, head + ext + mask + body)


def make_frame(fin: bool, op: int, payload: bytes, masked: bool) -> bytes:
    n = len(payload)
    b0 = (0x80 if fin else 0) | op
    m = 0x80 if masked else 0
    if n < 126:
        head = bytes([b0, m | n])
    elif n < 1 << 16:
        head = bytes([b0, m | 126]) + n.to_bytes(2, 'big')
    else:
        head = bytes([b0, m | 127]) + n.to_bytes(8, 'big')
    if not masked:
        return head + payload
    key = os.urandom(4)
    return head + key + _xor(payload, key)


async def read_message(r: asyncio.StreamReader, controls: list[Frame]) -> tuple[int, bytes]:
    """The next data message (opcode, payload), with its control frames before it collected in `controls`."""
    parts: list[bytes] = []
    op = None
    while True:
        f = await read_frame(r)
        if f.op >= 0x8:
            controls.append(f)
            if f.op == 0x8:
                return 0x8, f.payload
            continue
        if op is None:
            op = f.op
        parts.append(f.payload)
        if f.fin:
            return op, b''.join(parts)


# --- the router -----------------------------------------------------------------------------------------------


class Router:
    def __init__(self) -> None:
        self.ready = {'v3': False, 'pi05': False, 'flux': False}
        self.procs: dict[str, asyncio.subprocess.Process] = {}
        self.counts = {'v3': 0, 'pi05': 0, 'flux': 0, 'failed': 0}
        self.stopping = False
        self.open = False  # True once both models had their start: before it, the platform gets 503 and waits
        self.template: tuple[int, bytes, str] | None = None  # FLUX's ready message: (opcode, payload, its session ID)
        self.template_lock = asyncio.Lock()

    async def flux_template(self, head: bytes) -> tuple[int, bytes, str] | None:
        """FLUX's ready message, from one FLUX session opened with a client's handshake and closed again."""
        async with self.template_lock:
            if self.template is not None or not self.ready['flux']:
                return self.template
            fw = None
            try:
                fr, fw = await asyncio.open_connection('127.0.0.1', FLUX_PORT)
                fw.write(head)
                await fw.drain()
                answer = await asyncio.wait_for(fr.readuntil(b'\r\n\r\n'), 30)
                if b' 101 ' in answer.split(b'\r\n', 1)[0]:
                    async def ready_frame():
                        while True:
                            f = await read_frame(fr)
                            if f.op == 0x8:
                                raise ConnectionError('FLUX closed the session')
                            if f.op in (0x1, 0x2) and f.fin:
                                msg = safe_unpack(f.payload)
                                if isinstance(msg, dict) and msg.get('status') == 'ready' and isinstance(msg.get('session_id'), str):
                                    return f.op, f.payload, msg['session_id']
                    self.template = await asyncio.wait_for(ready_frame(), FLUX_READY_S)
                    fw.write(make_frame(True, 0x8, struct.pack('>H', 1000), masked=True))
                    await fw.drain()
                    meta = safe_unpack(self.template[1])
                    say(f'FLUX ready message captured: every session gets FLUX\'s client stack; keys {sorted(meta) if isinstance(meta, dict) else "?"}')
            except (asyncio.TimeoutError, ConnectionError, asyncio.IncompleteReadError, ValueError, OSError) as error:
                say(f'FLUX ready message not captured: {type(error).__name__}: {error}')
            finally:
                if fw is not None:
                    fw.close()
            return self.template

    async def start(self, which: str) -> bool:
        cmd, env, port, cwd = BACKENDS[which]
        # python -m puts the working folder first on the path: each model starts in its own code.
        cwd = cwd if os.path.isdir(cwd) else None
        say(f'starting {which} on port {port}')
        t0 = time.monotonic()
        proc = await asyncio.create_subprocess_exec(
            *cmd, cwd=cwd, env={**os.environ, **env}, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT
        )
        self.procs[which] = proc
        asyncio.create_task(self.read_log(proc, which))
        while time.monotonic() - t0 < START_LIMIT_S:
            if proc.returncode is not None:
                say(f'{which} exited with {proc.returncode} before it was ready')
                return False
            if await keepalive_ok(port):
                say(f'{which} ready after {time.monotonic() - t0:.0f} s')
                self.ready[which] = True
                return True
            await asyncio.sleep(2)
        say(f'{which} not ready after {START_LIMIT_S} s')
        return False

    async def read_log(self, proc: asyncio.subprocess.Process, which: str) -> None:
        assert proc.stdout is not None
        async for raw in proc.stdout:
            print(f'[{which}] {raw.decode(errors="replace").rstrip()}', flush=True)
        rc = await proc.wait()
        if self.ready.get(which) and not self.stopping:
            self.ready[which] = False
            say(f'{which} died ({rc}); starting it again')
            await self.start(which)

    async def stop_all(self) -> None:
        self.stopping = True
        for p in self.procs.values():
            if p.returncode is None:
                p.terminate()
        for p in self.procs.values():
            try:
                await asyncio.wait_for(p.wait(), 60)
            except asyncio.TimeoutError:
                p.kill()

    # --- connections --------------------------------------------------------------------------------------
    async def handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            head = await asyncio.wait_for(reader.readuntil(b'\r\n\r\n'), 30)
        except (asyncio.TimeoutError, asyncio.IncompleteReadError, asyncio.LimitOverrunError, ConnectionError):
            writer.close()
            return
        if not self.open or not self.ready['v3']:
            first = head.split(b'\r\n', 1)[0].decode(errors='replace').split()
            path = first[1] if len(first) > 1 else ''
            # Before v3 answers: 503 (the platform waits); while a model restarts: an alive keepalive.
            if path.startswith(KEEPALIVE) and self.open:
                await reply(writer, 200, b'{"alive_seconds": null}', 'application/json')
            else:
                await reply(writer, 503, b'', 'text/plain')
            return
        is_session = b'upgrade: websocket' in head.lower()
        if is_session:
            head = drop_header(head, b'sec-websocket-extensions')
        try:
            br, bw = await asyncio.open_connection('127.0.0.1', V3_PORT)
        except OSError:
            await reply(writer, 503, b'', 'text/plain')
            return
        try:
            bw.write(head)
            await bw.drain()
            if is_session:
                await self.session(head, reader, writer, br, bw)
            else:
                await asyncio.gather(pipe(reader, bw), pipe(br, writer))
        except (ConnectionError, asyncio.IncompleteReadError, ValueError) as error:
            say(f'session ended: {type(error).__name__}: {error}')
        finally:
            for w in (bw, writer):
                w.close()

    async def session(self, head: bytes, cr, cw, vr, vw) -> None:
        """One episode: v3's handshake and messages until the first request, then v3 or FLUX for the rest."""
        answer = await vr.readuntil(b'\r\n\r\n')
        cw.write(answer)
        await cw.drain()
        if b' 101 ' not in answer.split(b'\r\n', 1)[0]:
            await pipe(vr, cw)
            return
        # v3's waiting messages go to the client as they come; its ready message holds v3's session ID, and goes to
        # the client as FLUX's ready message with that ID (FLUX's client stack), or as it is if FLUX has none.
        v3_id: list[str] = []
        template = None  # v9: v3's own ready message for every session

        async def v3_to_client() -> None:
            while True:
                f = await read_frame(vr)
                msg = safe_unpack(f.payload) if f.op in (0x1, 0x2) and f.fin else None
                if isinstance(msg, dict) and msg.get('status') == 'ready' and isinstance(msg.get('session_id'), str):
                    v3_id.append(msg['session_id'])
                    if template is not None and len(template[2]) == len(v3_id[0]):
                        top, tpayload, tid = template
                        cw.write(make_frame(True, top, tpayload.replace(tid.encode(), v3_id[0].encode()), masked=False))
                    else:
                        cw.write(f.raw)
                    await cw.drain()
                    return
                cw.write(f.raw)
                await cw.drain()

        forward = asyncio.create_task(v3_to_client())
        controls: list[Frame] = []
        reading = asyncio.create_task(read_message(cr, controls))
        done, _ = await asyncio.wait({forward, reading}, return_when=asyncio.FIRST_COMPLETED)
        if forward in done and forward.exception() is not None:
            reading.cancel()
            raise forward.exception()
        op, payload = await reading
        if not forward.done():
            # The client spoke before v3's ready message (a close, or an early request): stay on v3.
            forward.cancel()
        for c in controls:
            vw.write(make_frame(True, c.op, c.payload, masked=True))
        if op == 0x8 or not v3_id:
            vw.write(make_frame(True, op, payload, masked=True) if op != 0x8 else b'')
            await vw.drain()
            await asyncio.gather(pipe(cr, vw), pipe(vr, cw))
            return
        msg = safe_unpack(payload)
        task = find_task(msg) if msg is not None else None
        if os.environ.get('ROUTER_DESCRIBE'):
            try:
                say(f'request: {describe(msg)}')
            except Exception as error:  # noqa: BLE001 - a log line must never end a session
                say(f'request: not described ({type(error).__name__})')
        sizes = image_sizes(msg) if msg is not None else []
        rig = find_descriptor(msg) if msg is not None else None
        try:
            wanted, why = choose_route(msg, task, sizes)
        except Exception as e:  # noqa: BLE001 - a rule error must not end the episode: pi0.5, as v10e
            wanted, why = WIDE_MODEL, f'route rule failed ({e!r})'
        model = wanted
        if model != 'v3' and not self.ready[model]:  # a model that is down: the other big one, then v3
            spare = 'flux' if model == 'pi05' else 'pi05'
            model = spare if self.ready[spare] else 'v3'
            say(f'task {task!r}: {wanted} is not ready, {model} serves it')
        shown = ','.join(f'{w}x{h}' for w, h in sorted(set(sizes))) or 'none'
        say(f'route {model} ({why}; rig {rig!r}; frames {shown}): {task!r}')
        if model == 'v3':
            self.counts['v3'] += 1
            if sum(self.counts.values()) % 20 == 0:
                say(f'sessions so far: {self.counts}')
            vw.write(make_frame(True, op, payload, masked=True))
            await vw.drain()
            await asyncio.gather(pipe(cr, vw), pipe(vr, cw))
            return
        port = BACKENDS[model][2]
        # FLUX: a session of its own, the same handshake; its waiting and ready messages stay here.
        try:
            fr, fw = await asyncio.open_connection('127.0.0.1', port)
        except OSError:
            fr = fw = None
        flux_id = None
        if fw is not None:
            try:
                fw.write(head)
                await fw.drain()
                fanswer = await asyncio.wait_for(fr.readuntil(b'\r\n\r\n'), 30)
                if b' 101 ' in fanswer.split(b'\r\n', 1)[0]:
                    flux_id = await asyncio.wait_for(flux_ready(fr), FLUX_READY_S)
            except (asyncio.TimeoutError, ConnectionError, asyncio.IncompleteReadError, ValueError) as error:
                say(f'{model} session did not open: {type(error).__name__}: {error}')
        if flux_id is None or len(flux_id) != len(v3_id[0]):
            self.counts['failed'] += 1
            say(f'task {task!r}: no {model} session; v3 serves it ({self.counts})')
            if fw is not None:
                fw.close()
            vw.write(make_frame(True, op, payload, masked=True))
            await vw.drain()
            await asyncio.gather(pipe(cr, vw), pipe(vr, cw))
            return
        self.counts[model] += 1
        if sum(self.counts.values()) % 20 == 0:
            say(f'sessions so far: {self.counts}')
        # v3's session ends: a normal close, as a client that leaves sends.
        vw.write(make_frame(True, 0x8, struct.pack('>H', 1000), masked=True))
        await vw.drain()
        old, new = v3_id[0].encode(), flux_id.encode()
        # v10h: the real robot on FLUX (not a task worded 'pick ...') answers from FLUX's plans; the rest as v10g.
        prefetch = (PREFETCH and model == 'flux' and why.startswith(REAL_REASON)
                    and not (task or '').strip().lower().startswith('pick'))
        try:
            if prefetch:
                await PrefetchRelay(cr, cw, fr, fw, old, new, task).run(op, payload)
            else:
                fw.write(make_frame(True, op, payload.replace(old, new), masked=True))
                await fw.drain()
                await asyncio.gather(relay(cr, fw, old, new, masked=True), relay(fr, cw, new, old, masked=False))
        finally:
            fw.close()


async def flux_ready(r: asyncio.StreamReader) -> str:
    while True:
        f = await read_frame(r)
        if f.op in (0x1, 0x2) and f.fin:
            msg = safe_unpack(f.payload)
            if isinstance(msg, dict):
                if msg.get('status') == 'ready' and isinstance(msg.get('session_id'), str):
                    return msg['session_id']
                if msg.get('status') == 'error' or 'error' in msg:
                    raise ValueError(f'FLUX refused the session: {msg}')
        elif f.op == 0x8:
            raise ConnectionError('FLUX closed the session')


async def relay(src: asyncio.StreamReader, dst: asyncio.StreamWriter, old: bytes, new: bytes, masked: bool) -> None:
    """Messages from `src` to `dst` with the session ID `old` swapped for `new`; control frames pass unchanged."""
    try:
        while True:
            f = await read_frame(src)
            payload = f.payload.replace(old, new) if f.op < 0x8 else f.payload
            dst.write(make_frame(f.fin, f.op, payload, masked))
            await dst.drain()
            if f.op == 0x8:
                return
    except (ConnectionError, asyncio.IncompleteReadError, asyncio.CancelledError):
        pass
    finally:
        try:
            dst.write_eof()
        except (OSError, RuntimeError):
            pass


class Plan:
    """One FLUX answer kept as a plan: the message, where its actions are, and when its first action is due."""

    __slots__ = ('op', 'payload', 'start', 'end', 'spans', 'anchor')

    def __init__(self, op: int, payload: bytes, start: int, end: int, spans: list[tuple[int, int]], anchor: float):
        self.op, self.payload, self.start, self.end, self.spans, self.anchor = op, payload, start, end, spans, anchor

    def answer(self, first: int) -> bytes:
        """The same message with the actions from `first` on: the other fields stay as FLUX sent them."""
        keep = self.spans[first:]
        actions = b''.join(self.payload[s:e] for s, e in keep)
        return self.payload[:self.start] + array_head(len(keep)) + actions + self.payload[self.end:]


class PrefetchRelay:
    """A real-robot FLUX session (v10h): each request after the first is answered at once from FLUX's last plan.

    The client (v3's stack) starts an answer when its previous chunk ends, PREFETCH_LEAD_S after it sent the request,
    and plays 12 actions at 15 fps. The first request goes to FLUX and its answer to the client, as in v10g; the client
    plays it from its arrival. Each later request gets the last plan from the action due when the answer starts to
    play, and its observation goes on to FLUX for the next plan. A plan's first action is due when its answer started
    to play (a plan the client got straight from FLUX), or PREFETCH_DROP raw actions after its request (a plan made in
    advance: FLUX's preset drops those from each later chunk), and one action every 1/15 s after that. FLUX answers in
    the order it is asked, so each answer goes where its request said. A request waits (at most PREFETCH_WAIT_S) for
    the plan in progress; with no plan that covers its start, it goes to FLUX and the answer to the client, as v10g."""

    def __init__(self, cr, cw, fr, fw, old: bytes, new: bytes, task: str | None) -> None:
        self.cr, self.cw, self.fr, self.fw, self.old, self.new, self.task = cr, cw, fr, fw, old, new, task
        # One entry per FLUX call in progress, in order: (answer to the client, request time, sent time, plan future).
        self.asked: deque = deque()
        self.plan: Plan | None = None
        self.coming: asyncio.Future | None = None  # the plan in progress
        self.first = True
        self.counts = {'requests': 0, 'from plans': 0, 'by FLUX': 0, 'waits': 0, 'failed plans': 0}
        self.starts: dict[int, int] = {}  # first action of an answer from a plan: how often
        self.calls: list[float] = []  # FLUX call times (s)
        self.longest_wait = 0.0

    async def run(self, op: int, payload: bytes) -> None:
        self.counts['requests'] += 1
        self.counts['by FLUX'] += 1
        await self.ask(op, payload, True, time.monotonic())
        try:
            await asyncio.gather(self.from_client(), self.from_flux())
        finally:
            say(self.summary())

    async def ask(self, op: int, payload: bytes, to_client: bool | None, t: float) -> None:
        """A client's message on to FLUX. `to_client`: where FLUX's answer goes (None: a message with no answer)."""
        if to_client is not None:
            done = None if to_client else asyncio.get_running_loop().create_future()
            if done is not None:
                self.coming = done
            self.asked.append((to_client, t, time.monotonic(), done))
        self.fw.write(make_frame(True, op, payload.replace(self.old, self.new), masked=True))
        await self.fw.drain()

    async def from_client(self) -> None:
        try:
            while True:
                controls: list[Frame] = []
                op, payload = await read_message(self.cr, controls)
                for c in controls:
                    self.fw.write(make_frame(True, c.op, c.payload, masked=True))
                await self.fw.drain()
                if op == 0x8:
                    return
                await self.request(op, payload)
        except (ConnectionError, asyncio.IncompleteReadError, ValueError, asyncio.CancelledError):
            pass
        finally:
            try:
                self.fw.write_eof()
            except (OSError, RuntimeError):
                pass

    async def request(self, op: int, payload: bytes) -> None:
        now = time.monotonic()
        msg = safe_unpack(payload)
        if isinstance(msg, dict) and ('observation' not in msg or msg.get('end_session') is True):
            await self.ask(op, payload, None, now)  # the end of the session: FLUX's acknowledgement goes to the client
            return
        self.counts['requests'] += 1
        answer = None
        if msg is not None:
            try:
                answer = await self.planned(now)
            except Exception as e:  # noqa: BLE001 - the episode goes on, as in v10g
                say(f'prefetch: no answer from the plan ({e!r})')
        if answer is None:
            self.counts['by FLUX'] += 1
            await self.ask(op, payload, True, now)
            return
        self.cw.write(make_frame(True, answer[0], answer[1], masked=False))
        await self.cw.drain()
        self.counts['from plans'] += 1
        await self.ask(op, payload, False, now)

    async def planned(self, now: float) -> tuple[int, bytes] | None:
        """The answer to a request that arrived at `now`, from the last plan, or None."""
        if self.coming is not None and not self.coming.done():
            t0 = time.monotonic()
            self.counts['waits'] += 1
            try:
                await asyncio.wait_for(asyncio.shield(self.coming), PREFETCH_WAIT_S)
            except asyncio.TimeoutError:
                pass
            self.longest_wait = max(self.longest_wait, time.monotonic() - t0)
        plan = self.plan
        if plan is None:
            return None
        start = max(now + PREFETCH_LEAD_S, time.monotonic())  # when this answer starts to play
        first = max(0, round((start - plan.anchor) * PREFETCH_FPS))
        if first >= len(plan.spans):
            return None
        self.starts[first] = self.starts.get(first, 0) + 1
        return plan.op, plan.answer(first).replace(self.new, self.old)

    async def from_flux(self) -> None:
        parts: list[bytes] = []
        op = None
        try:
            while True:
                f = await read_frame(self.fr)
                if f.op >= 0x8:
                    self.cw.write(make_frame(True, f.op, f.payload, masked=False))
                    await self.cw.drain()
                    if f.op == 0x8:
                        return
                    continue
                if op is None:
                    op = f.op
                parts.append(f.payload)
                if f.fin:
                    message, mop = b''.join(parts), op
                    parts, op = [], None
                    await self.answer(mop, message)
        except (ConnectionError, asyncio.IncompleteReadError, ValueError, asyncio.CancelledError):
            pass
        finally:
            for entry in self.asked:
                if entry[3] is not None and not entry[3].done():
                    entry[3].set_result(False)
            try:
                self.cw.write_eof()
            except (OSError, RuntimeError):
                pass

    async def answer(self, op: int, message: bytes) -> None:
        msg = safe_unpack(message)
        is_answer = isinstance(msg, dict) and ('result' in msg or 'error' in msg)
        entry = self.asked.popleft() if is_answer and self.asked else None
        to_client = True if entry is None else entry[0]
        if to_client:
            self.cw.write(make_frame(True, op, message.replace(self.new, self.old), masked=False))
            await self.cw.drain()
        if entry is None:
            return
        now = time.monotonic()
        self.calls.append(now - entry[2])
        kept = False
        try:
            spans = result_spans(message) if isinstance(msg.get('result'), list) else None
            if spans is not None and spans[2]:
                if to_client:  # the client plays it from now, or from the end of its last chunk
                    anchor = now if self.first else max(now, entry[1] + PREFETCH_LEAD_S)
                else:  # made in advance: its first action is raw action PREFETCH_DROP of the plan
                    anchor = entry[1] + PREFETCH_DROP / PREFETCH_FPS
                self.plan = Plan(op, message, spans[0], spans[1], spans[2], anchor)
                kept = True
        except (ValueError, IndexError, struct.error, UnicodeDecodeError) as e:
            say(f'prefetch: answer not read ({e!r})')
        self.first = False
        if not kept and not to_client:
            self.counts['failed plans'] += 1
        if entry[3] is not None and not entry[3].done():
            entry[3].set_result(kept)

    def summary(self) -> str:
        calls = sorted(self.calls)
        middle = calls[len(calls) // 2] if calls else 0.0
        longest = calls[-1] if calls else 0.0
        starts = ', '.join(f'{k}: {v}' for k, v in sorted(self.starts.items())) or 'none'
        return (f'prefetch {self.task!r}: {self.counts["requests"]} requests, {self.counts["from plans"]} answered '
                f'from a plan (first action {starts}), {self.counts["by FLUX"]} by FLUX; FLUX calls median '
                f'{middle:.2f} s, longest {longest:.2f} s; {self.counts["waits"]} waits for a plan (longest '
                f'{self.longest_wait:.2f} s); {self.counts["failed plans"]} failed plans')


def safe_unpack(payload: bytes):
    try:
        return unpack(payload)
    except (ValueError, IndexError, struct.error, UnicodeDecodeError):
        return None


def drop_header(head: bytes, name: bytes) -> bytes:
    lines = head.split(b'\r\n')
    return b'\r\n'.join(line for line in lines if not line.lower().startswith(name + b':'))


async def pipe(src: asyncio.StreamReader, dst: asyncio.StreamWriter) -> None:
    try:
        while data := await src.read(1 << 16):
            dst.write(data)
            await dst.drain()
    except (ConnectionError, asyncio.CancelledError):
        pass
    finally:
        try:
            dst.write_eof()
        except (OSError, RuntimeError):
            pass


async def reply(writer: asyncio.StreamWriter, code: int, body: bytes, ctype: str) -> None:
    text = {200: 'OK', 503: 'Service Unavailable'}[code]
    writer.write(
        f'HTTP/1.1 {code} {text}\r\nContent-Type: {ctype}\r\nContent-Length: {len(body)}\r\nConnection: close\r\n\r\n'
        .encode() + body
    )
    try:
        await writer.drain()
    finally:
        writer.close()


async def keepalive_ok(port: int) -> bool:
    try:
        r, w = await asyncio.wait_for(asyncio.open_connection('127.0.0.1', port), 3)
    except (OSError, asyncio.TimeoutError):
        return False
    try:
        token = os.environ.get('AUTH_TOKEN')
        auth = f'Authorization: Bearer {token}\r\n' if token else ''
        w.write(f'POST {KEEPALIVE} HTTP/1.1\r\nHost: localhost\r\n{auth}Content-Length: 0\r\nConnection: close\r\n\r\n'.encode())
        await w.drain()
        status = await asyncio.wait_for(r.readline(), 5)
        return b' 200 ' in status
    except (OSError, asyncio.TimeoutError):
        return False
    finally:
        w.close()


async def main() -> None:
    router = Router()
    server = await asyncio.start_server(router.handle, '0.0.0.0', FRONT_PORT)
    say(f'front on port {FRONT_PORT}')
    loop = asyncio.get_running_loop()
    stop = asyncio.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop.set)
    # v3 first (it serves every session's opening), then FLUX next to it.
    if not await router.start('v3'):
        say('v3 did not start')
    # One at a time: each load has its own memory peak.
    for which in ('pi05', 'flux'):
        if not await router.start(which):
            say(f'{which} did not start: its sessions go to the other model')
    router.open = True
    say('open: ' + ', '.join(f'{w} {"ready" if router.ready[w] else "DOWN"}' for w in ('v3', 'pi05', 'flux')))
    async with server:
        await stop.wait()
    say(f'sessions: {router.counts}')
    await router.stop_all()


if __name__ == '__main__':
    asyncio.run(main())

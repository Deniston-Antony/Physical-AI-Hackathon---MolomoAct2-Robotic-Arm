"""pi0.5 DROID (openpi pi05_droid_jointpos) for the Risers router, v10l: pi0.5 + the InSync planner.

As v10h's server (drop 3 lead actions; PI05_KEEP / PI05_SPEED as in v10i, here defaulting to v10h's behaviour:
KEEP 12, SPEED 1), plus a System-2 planner (v10l, 6 Dec 2026, user: "proceed with building the insync"):
insync-robotics/robolab-qwen35-insync-planner-pi05, a Qwen3.5-4B fine-tuned to tell a frozen pi05_droid_jointpos
the next sub-task of a RoboLab task (InSync paper: RoboLab-120 vague instructions 17.8% -> 30.3%).

How: the deployment's codec is wrapped (PolicyDeployment.__post_init__ patch). For each session, before the codec
resizes the frames to 224x224, the wrapper keeps the full exterior and wrist frames and the task text; after the
codec it replaces the `prompt` that pi0.5 reads with the planner's latest sub-task. A worker thread asks the planner
(planner_server.py, a separate process on the v3 venv: torch 2.7.1, transformers 5.11) for a new sub-task every
PLANNER_PERIOD_S (default 10 s, InSync's 150 steps at 15 Hz). Asking never blocks pi0.5: until the first answer, and
whenever the planner is down or slow, pi0.5 keeps the last instruction (at first the task itself).

Scope: every pi0.5 session whose task is not in MolmoSpaces' standard wording (route_rule.is_molmospaces), i.e.
RoboLab sessions, the real robot and the MolmoSpaces lab set. PLANNER=0 switches the planner off (v10h exactly).
"""

import logging
import os
import queue
import subprocess
import sys
import threading
import time
from multiprocessing.connection import Client

import configuronic as cfn
import numpy as np
import pos3

from pimm.logging import init_logging
from positronic.offboard import spec as offboard_spec
from positronic.vendors.openpi import ensure_paligemma_tokenizer
from positronic.vendors.openpi import server as openpi_server

LEAD_ACTIONS = 3  # 0.2 s at 15 Hz; a chunk has 15 actions, so 12 stay for the 0.7667 s window
OPENPI_PORT = 8003
KEEP = int(os.environ.get('PI05_KEEP', '12'))
SPEED = float(os.environ.get('PI05_SPEED', '1'))
SLOW_RAD = float(os.environ.get('PI05_SLOW_RAD', '0.08'))
PLANNER = os.environ.get('PLANNER', '1') != '0'
PLANNER_PERIOD_S = float(os.environ.get('PLANNER_PERIOD_S', '10'))
PLANNER_SOCK = os.environ.get('PLANNER_SOCK', '/tmp/risers_planner.sock')
PLANNER_PY = os.environ.get('PLANNER_PY', '/v3/positronic/.venv/bin/python')
PLANNER_DIR = os.environ.get('PLANNER_DIR', '/opt/insync_planner')
PLANNER_OFF_FLAG = os.environ.get('PLANNER_OFF_FLAG', '/tmp/risers_planner_off')
_stats = {'calls': 0, 'sped up': 0}
log = logging.getLogger('pi05v10l')


def speed_up(a: np.ndarray, speed: float) -> np.ndarray:
    """The chunk `a` (actions x [7 joints, gripper, ...]) resampled every `speed` actions."""
    t = np.arange(0.0, len(a) - 1 + 1e-9, speed)
    i0 = np.floor(t).astype(int)
    i1 = np.minimum(i0 + 1, len(a) - 1)
    w = (t - i0)[:, None]
    out = a[np.rint(t).astype(int)].copy()
    out[:, :7] = (1 - w) * a[i0, :7] + w * a[i1, :7]
    return out


def transform(actions: np.ndarray) -> np.ndarray:
    a = np.asarray(actions)[LEAD_ACTIONS:]
    _stats['calls'] += 1
    if SPEED > 1 and len(a) > 1 and float(np.abs(a[-1, :7] - a[0, :7]).max()) < SLOW_RAD:
        a = speed_up(a, SPEED)
        _stats['sped up'] += 1
    if _stats['calls'] % 100 == 0:
        logging.warning('PI05V10L keep=%d speed=%.2f %s planner %s', KEEP, SPEED, _stats, Planner.stats)
    return a[:KEEP]


# --- planner -------------------------------------------------------------------------------------------------------
def _is_molmospaces(task: str) -> bool:
    try:
        sys.path.insert(0, '/router')
        from route_rule import is_molmospaces
        return is_molmospaces(task)
    except Exception:
        return False


def _frame(obs: dict, key: str):
    v = obs.get(key)
    if v is None:
        return None
    a = np.asarray(v)
    while a.ndim > 3:
        a = a[-1]
    return a if a.ndim == 3 and a.shape[-1] == 3 else None


class Session:
    def __init__(self, n: int) -> None:
        self.n = n
        self.goal: str | None = None
        self.on = False
        self.instruction: str | None = None
        self.hist: list[np.ndarray] = []
        self.ext = self.wrist = None
        self.next_at = 0.0
        self.waiting = False
        self.decisions = 0


class Planner:
    """One connection to planner_server.py, one worker thread; each session has at most one request waiting."""
    stats = {'sessions': 0, 'decisions': 0, 'fallbacks': 0, 'errors': 0, 'dt_sum': 0.0}

    def __init__(self) -> None:
        self.q: queue.Queue[Session] = queue.Queue()
        self.conn = None
        threading.Thread(target=self.work, daemon=True).start()

    def connect(self):
        if self.conn is None:
            self.conn = Client(PLANNER_SOCK, family='AF_UNIX', authkey=b'risers-planner')
        return self.conn

    def work(self) -> None:
        while True:
            s = self.q.get()
            try:
                req = {'goal': s.goal, 'ext': s.ext, 'wrist': s.wrist, 'hist': list(s.hist[-5:])}
                conn = self.connect()
                conn.send(req)
                res = conn.recv()
                s.hist.append(req['ext'])
                del s.hist[:-5]
                s.decisions += 1
                Planner.stats['decisions'] += 1
                Planner.stats['dt_sum'] += res.get('dt', 0.0)
                if res.get('fallback'):
                    Planner.stats['fallbacks'] += 1
                if res.get('instruction'):
                    if res['instruction'] != s.instruction:
                        log.warning('PLAN s%d #%d %.2fs %r -> %r', s.n, s.decisions, res.get('dt', 0), s.goal[:60],
                                    res['instruction'][:100])
                    s.instruction = res['instruction']
            except Exception as e:  # the planner is optional: pi0.5 keeps its last instruction
                Planner.stats['errors'] += 1
                if Planner.stats['errors'] <= 5 or Planner.stats['errors'] % 100 == 0:
                    log.warning('planner request failed (%d): %r', Planner.stats['errors'], e)
                self.conn = None
            finally:
                s.next_at = time.monotonic() + PLANNER_PERIOD_S
                s.waiting = False

    def observe(self, s: Session, obs: dict) -> None:
        if s.goal is None:
            s.goal = str(obs.get('task') or '')
            # PLANNER_OFF_FLAG (test runs only): while this file exists, new sessions run without the planner.
            s.on = bool(s.goal) and not _is_molmospaces(s.goal) and not os.path.exists(PLANNER_OFF_FLAG)
            log.warning('PLANNER s%d %s for %r', s.n, 'on' if s.on else 'off', s.goal[:80])
        if not s.on:
            return
        ext, wrist = _frame(obs, 'image.exterior'), _frame(obs, 'image.wrist')
        if ext is None or wrist is None:
            return
        s.ext, s.wrist = ext, wrist
        if not s.waiting and time.monotonic() >= s.next_at:
            s.waiting = True
            self.q.put(s)


_planner: Planner | None = None


class PlannerCodec:
    """The deployment's codec, with the planner's sub-task put in place of pi0.5's prompt."""

    def __init__(self, inner) -> None:
        self._inner = inner

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def wrap(self, function, **kw):
        Planner.stats['sessions'] += 1
        s = Session(Planner.stats['sessions'])

        def to_model(encoded):
            if s.on and s.instruction and isinstance(encoded, dict) and 'prompt' in encoded:
                encoded = dict(encoded)
                encoded['prompt'] = s.instruction
            return function(encoded)

        inner_call = self._inner.wrap(to_model, **kw)

        def call(obs):
            try:
                _planner.observe(s, obs)
            except Exception as e:
                log.warning('planner observe failed: %r', e)
            return inner_call(obs)

        return call


def install_planner() -> None:
    global _planner
    env = {k: v for k, v in os.environ.items() if not k.startswith(('VIRTUAL_ENV', 'UV_', 'XLA_'))}
    env.update(PYTHONPATH='/router', PLANNER_DIR=PLANNER_DIR, PLANNER_SOCK=PLANNER_SOCK, HF_HUB_OFFLINE='1',
               TRANSFORMERS_OFFLINE='1', PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True')
    subprocess.Popen([PLANNER_PY, '/router/planner_server.py'], env=env, cwd='/router')
    _planner = Planner()
    post = offboard_spec.PolicyDeployment.__post_init__

    def patched(self):
        post(self)
        if self.codec is not None and not isinstance(self.codec, PlannerCodec):
            object.__setattr__(self, 'codec', PlannerCodec(self.codec))

    offboard_spec.PolicyDeployment.__post_init__ = patched


COMMANDS = {
    'droid_jointpos_lead': openpi_server.serve.override(
        model=openpi_server.openpi_model.override(
            config_name='pi05_droid_jointpos', transform_actions=transform, openpi_ws_port=OPENPI_PORT
        ),
        pipeline=openpi_server.droid_jointpos_pipe,
    ),
}


if __name__ == '__main__':
    init_logging()
    logging.warning('PI05V10L keep=%d speed=%.2f slow_rad=%.3f planner=%s period=%.0fs', KEEP, SPEED, SLOW_RAD,
                    PLANNER, PLANNER_PERIOD_S)
    if PLANNER:
        install_planner()
    ensure_paligemma_tokenizer()
    with pos3.mirror():
        cfn.cli(COMMANDS)

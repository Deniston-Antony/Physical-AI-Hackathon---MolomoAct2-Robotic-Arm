"""pi0.5 DROID (openpi pi05_droid_jointpos, the checkpoint of positro/pi05-droid) for the Risers router.

Every router session runs v3's client stack. That stack asks for the next chunk 0.2 s before the current chunk ends,
so the first LEAD_ACTIONS actions of a pi0.5 chunk are in the past when the chunk starts. This server drops them.
The openpi subprocess listens on port 8003, because v3 has port 8001.
Run with the python of /positronic/.venv (positronic 0.4.12 of positro/pi05-droid).

v10i (5 Dec 2026, user: cheap adjustments to how pi0.5 runs; the user chose to submit both changes on 5 Dec, untested in
the simulator) adds two settings. v10i's defaults turn both on; PI05_KEEP=12 PI05_SPEED=1 give v10h's behaviour exactly:
  PI05_KEEP   actions returned per answer after the lead drop (v10i default 8; 12 = all, as v10h). 8: pi0.5 sees the scene again
              after 0.53 s instead of 0.8 s (replan more often).
  PI05_SPEED  >1 plays a slow chunk faster (v10i default 1.5; 1 = off, as v10h). A chunk is slow when no joint moves more than
              PI05_SLOW_RAD (default 0.08 rad) from its first to its last action: the arm is hesitating. Such a
              chunk is resampled every PI05_SPEED actions (linear in the joints; the gripper takes the nearest
              action), so the same path is played in less time and pi0.5 is asked again sooner.
"""

import logging
import os

import configuronic as cfn
import numpy as np
import pos3

from pimm.logging import init_logging
from positronic.vendors.openpi import ensure_paligemma_tokenizer
from positronic.vendors.openpi import server as openpi_server

LEAD_ACTIONS = 3  # 0.2 s at 15 Hz; a chunk has 15 actions, so 12 stay for the 0.7667 s window
OPENPI_PORT = 8003
KEEP = int(os.environ.get('PI05_KEEP', '8'))
SPEED = float(os.environ.get('PI05_SPEED', '1.5'))
SLOW_RAD = float(os.environ.get('PI05_SLOW_RAD', '0.08'))
_stats = {'calls': 0, 'sped up': 0}


def speed_up(a: np.ndarray, speed: float) -> np.ndarray:
    """The chunk `a` (actions x [7 joints, gripper, ...]) resampled every `speed` actions."""
    t = np.arange(0.0, len(a) - 1 + 1e-9, speed)
    i0 = np.floor(t).astype(int)
    i1 = np.minimum(i0 + 1, len(a) - 1)
    w = (t - i0)[:, None]
    out = a[np.rint(t).astype(int)].copy()  # gripper and any extra columns: nearest action
    out[:, :7] = (1 - w) * a[i0, :7] + w * a[i1, :7]
    return out


def transform(actions: np.ndarray) -> np.ndarray:
    a = np.asarray(actions)[LEAD_ACTIONS:]
    _stats['calls'] += 1
    if SPEED > 1 and len(a) > 1 and float(np.abs(a[-1, :7] - a[0, :7]).max()) < SLOW_RAD:
        a = speed_up(a, SPEED)
        _stats['sped up'] += 1
    if _stats['calls'] % 100 == 0:
        logging.warning('PI05V10I keep=%d speed=%.2f slow_rad=%.3f %s', KEEP, SPEED, SLOW_RAD, _stats)
    return a[:KEEP]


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
    logging.warning('PI05V10I keep=%d speed=%.2f slow_rad=%.3f', KEEP, SPEED, SLOW_RAD)
    ensure_paligemma_tokenizer()
    with pos3.mirror():
        cfn.cli(COMMANDS)

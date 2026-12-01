"""pi0.5 DROID for the Risers router, camera test (1 Dec): v9.1's pi05_server.py plus a choice of the outside camera.

PI05_CAMERA=image.exterior (default, as v9.1) or image.exterior_2: the camera that pi0.5 gets as its exterior image.
CameraSwap runs first in the server codec: it swaps the two outside cameras when PI05_CAMERA=image.exterior_2, passes
actions back unchanged, and logs every 200 calls which cameras arrived and which shoulder image.exterior is on
(the check of our FLUX server: the left shoulder camera sees the robot base in the lower right).
Run with the python of /positronic/.venv (positronic 0.4.12 of positro/pi05-droid).
"""

import collections
import logging
import os

import configuronic as cfn
import numpy as np
import pos3

from pimm.logging import init_logging
from positronic.policy.base import FieldUse
from positronic.policy.codecs.base import Codec
from positronic.vendors.openpi import codecs as openpi_codecs
from positronic.vendors.openpi import ensure_paligemma_tokenizer
from positronic.vendors.openpi import server as openpi_server

LEAD_ACTIONS = 3  # 0.2 s at 15 Hz; a chunk has 15 actions, so 12 stay for the 0.7667 s window
OPENPI_PORT = 8003
EXT, EXT2 = 'image.exterior', 'image.exterior_2'
CAMERA = os.environ.get('PI05_CAMERA', EXT)
log = logging.getLogger('camtest')


def drop_lead(actions: np.ndarray) -> np.ndarray:
    return actions[LEAD_ACTIONS:]


def _white_lean(img: np.ndarray) -> float:
    h, w, _ = img.shape
    rgb = np.asarray(img, dtype=np.int16)
    white = (rgb.min(axis=2) > 170) & (rgb.max(axis=2) - rgb.min(axis=2) < 30)
    lower = white[h // 2 :]
    return float(lower[:, 2 * w // 3 :].mean() - lower[:, : w // 3].mean())


class CameraSwap(Codec):
    WIRE_NAME = 'risers_camera_swap'

    def __init__(self, camera: str):
        self.camera = camera
        self.calls = 0
        self.count = collections.Counter()

    def encode(self, data: dict) -> dict:
        self.calls += 1
        a, b = data.get(EXT), data.get(EXT2)
        both = isinstance(a, np.ndarray) and isinstance(b, np.ndarray) and a.ndim == 3 and b.ndim == 3
        self.count['both cameras' if both else 'exterior_2 missing' if a is not None else 'exterior missing'] += 1
        if both and self.calls % 20 == 1:
            self.count['image.exterior left' if _white_lean(a) > _white_lean(b) else 'image.exterior right'] += 1
        if self.calls % 200 == 1:
            log.warning('CAMTEST camera=%s calls=%d %s', self.camera, self.calls, dict(self.count))
        if self.camera == EXT2 and both:
            data = {**data, EXT: b, EXT2: a}
        return data

    def decode(self, data):
        return data

    def field_use(self, field: str) -> FieldUse:
        return FieldUse.OTHER if field in (EXT, EXT2) else FieldUse.FORWARDED


@cfn.config(inner=openpi_codecs.droid_jointpos, camera=CAMERA)
def camera_codec(inner: Codec, camera: str) -> Codec:
    return CameraSwap(camera) | inner


COMMANDS = {
    'droid_jointpos_lead': openpi_server.serve.override(
        model=openpi_server.openpi_model.override(
            config_name='pi05_droid_jointpos', transform_actions=drop_lead, openpi_ws_port=OPENPI_PORT
        ),
        pipeline=openpi_server.droid_jointpos_pipe.override(codec=camera_codec),
    ),
}


if __name__ == '__main__':
    init_logging()
    ensure_paligemma_tokenizer()
    log.warning('CAMTEST pi0.5 outside camera: %s', CAMERA)
    with pos3.mirror():
        cfn.cli(COMMANDS)

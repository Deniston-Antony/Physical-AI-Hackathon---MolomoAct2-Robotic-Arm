"""pi0.5 DROID (openpi pi05_droid_jointpos, the checkpoint of positro/pi05-droid) for the Risers router v9.

Every router session runs v3's client stack. That stack asks for the next chunk 0.2 s before the current chunk ends,
so the first LEAD_ACTIONS actions of a pi0.5 chunk are in the past when the chunk starts. This server drops them.
The openpi subprocess listens on port 8003, because v3 has port 8001.
Run with the python of /positronic/.venv (positronic 0.4.12 of positro/pi05-droid).
"""

import configuronic as cfn
import numpy as np
import pos3

from pimm.logging import init_logging
from positronic.vendors.openpi import ensure_paligemma_tokenizer
from positronic.vendors.openpi import server as openpi_server

LEAD_ACTIONS = 3  # 0.2 s at 15 Hz; a chunk has 15 actions, so 12 stay for the 0.7667 s window
OPENPI_PORT = 8003


def drop_lead(actions: np.ndarray) -> np.ndarray:
    return actions[LEAD_ACTIONS:]


COMMANDS = {
    'droid_jointpos_lead': openpi_server.serve.override(
        model=openpi_server.openpi_model.override(
            config_name='pi05_droid_jointpos', transform_actions=drop_lead, openpi_ws_port=OPENPI_PORT
        ),
        pipeline=openpi_server.droid_jointpos_pipe,
    ),
}


if __name__ == '__main__':
    init_logging()
    ensure_paligemma_tokenizer()
    with pos3.mirror():
        cfn.cli(COMMANDS)

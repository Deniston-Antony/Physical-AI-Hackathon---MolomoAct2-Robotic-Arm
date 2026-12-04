"""v3's model server with its 144 LLM block linears in int8 (risers_v3q8; the image ships model_q8.pt, not the
bf16 model.pt). Same arguments as `python -m positronic.vendors.molmobot.server`."""
import os
import runpy
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import risers_v3q8  # noqa: E402
from positronic.vendors.molmobot import policy  # noqa: E402

policy._MmapCheckpointWrapper._load_checkpoint = risers_v3q8.load_q8
sys.argv[0] = 'positronic.vendors.molmobot.server'
runpy.run_module('positronic.vendors.molmobot.server', run_name='__main__', alter_sys=True)

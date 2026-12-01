"""Router v7 front on this PC (test only): the real v3 (MolmoBot-Img-DROID, v6's code and flags) behind it, a
stand-in in FLUX's place (real FLUX and a MolmoSpaces runner do not fit this PC's 31 GB RAM together)."""
import asyncio, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import front  # noqa: E402
H = os.path.expanduser('~')
front.V3_CMD = [f'{H}/molmobot_src/venv/bin/python', *front.V3_CMD[1:]]
front.V3_CMD = [a.replace('/opt/molmobot/MolmoBot-Img-DROID', f'{H}/molmobot_src/MolmoBot-Img-DROID') for a in front.V3_CMD]
front.V3_ENV = {'PYTHONPATH': f'{H}/molmobot_src/repo/MolmoBot', 'HF_HUB_OFFLINE': '1',
                'PYTORCH_CUDA_ALLOC_CONF': 'expandable_segments:True'}
front.FLUX_CMD = [sys.executable, os.path.join(HERE, 'fake_server.py'), 'flux', str(front.FLUX_PORT)]
asyncio.run(front.main())

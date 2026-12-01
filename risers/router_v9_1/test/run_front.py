"""The router v5 front with the stand-in servers in place of v3 and FLUX (test only)."""
import asyncio, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import front  # noqa: E402
PY = sys.executable
front.V3_CMD = [PY, os.path.join(HERE, 'fake_server.py'), 'v3', str(front.V3_PORT)]
front.FLUX_CMD = [PY, os.path.join(HERE, 'fake_server.py'), 'flux', str(front.FLUX_PORT)]
front.V3_ENV = {}
front.FLUX_ENV = {}
asyncio.run(front.main())

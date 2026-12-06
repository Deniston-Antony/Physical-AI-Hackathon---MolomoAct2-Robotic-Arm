"""Runs the real router front (argv[1]) on port 8000 with stand-in backends (fake_policy.py) instead of the models.
FLUX's stand-in takes FAKE_FLUX_DELAY seconds per call (default 0.53, as measured on the robot on 4 Dec).

Usage: python run_front.py <router front.py> <fake_policy.py>
"""
import asyncio
import importlib.util
import os
import sys

front_path, fake = sys.argv[1], sys.argv[2]
spec = importlib.util.spec_from_file_location('front', front_path)
front = importlib.util.module_from_spec(spec)
spec.loader.exec_module(front)
py = sys.executable
delay = os.environ.get('FAKE_FLUX_DELAY', '0.53')
jitter = os.environ.get('FAKE_FLUX_JITTER', '0.03')
cwd = os.environ.get('FAKE_CWD', '.')


def backend(kind: str, port: int, *extra: str):
    return [py, fake, '--front', front_path, '--port', str(port), '--kind', kind, *extra], {}, port, cwd


front.BACKENDS = {
    'v3': backend('v3', front.V3_PORT),
    'pi05': backend('pi05', front.PI05_PORT),
    'flux': backend('flux', front.FLUX_PORT, '--delay', delay, '--jitter', jitter),
}
asyncio.run(front.main())

"""robot_client.py's requests as positronic's server reads them (serialization.deserialise): arrays and frames must
come back as numpy arrays, as the observation codec needs (np.asarray(data[f], dtype=np.float32))."""
import importlib.util, sys
import numpy as np, msgpack
sys.argv = ['robot_client.py', '--host', 'x', '--out', '/dev/null'] + sys.argv[2:]
spec = importlib.util.spec_from_file_location('rc', sys.argv_path if False else __import__('os').environ['RC'])
rc = importlib.util.module_from_spec(spec)
src = open(__import__('os').environ['RC']).read().replace('asyncio.run(main())', '')
exec(compile(src, 'robot_client.py', 'exec'), rc.__dict__)
from positronic_model_server.serialization import deserialise
for elapsed in (0.0, 30.0):
    obs = rc.observation(elapsed, 0)
    back = deserialise(msgpack.packb({'session_id': 'x', 'observation': obs}, use_bin_type=True))['observation']
    for k in ('robot_state.q', 'robot_state.dq', 'image.exterior', 'image.exterior_2', 'image.wrist'):
        v = back[k]; assert isinstance(v, np.ndarray), (k, type(v))
        print(k, v.dtype, v.shape, end=' | ')
    print('grip', back['grip'], '| task', back['task'], '| q as float32:', np.asarray(back['robot_state.q'], dtype=np.float32).round(2))

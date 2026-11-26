"""Router v5 front, end to end: real servers (stand-in models) behind it, real clients in front, mixed tasks at once."""
import asyncio, os, sys, threading, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import front  # noqa: E402
import subprocess  # noqa: E402

LOG = open(os.path.join(HERE, 'front.log'), 'w')
proc = subprocess.Popen([sys.executable, os.path.join(HERE, 'run_front.py')], stdout=LOG, stderr=subprocess.STDOUT)

from positronic.policy.remote import RemotePolicy  # noqa: E402
from positronic.policy.executor import Executor  # noqa: E402
from positronic_wire import wire  # noqa: E402

TASKS = ['pick up the mug.', 'Take the bananas out', 'close the drawer.', 'Put the red BBQ sauce bottles in the grey bin',
         'Pick up the apple and place it next to the bowl', 'Stack the green block on the red one']
results, errors = {}, []


def episode(task):
    try:
        policy = RemotePolicy('websocket', wire.HostPortAddress('127.0.0.1', front.FRONT_PORT, wire.SESSION_PATH, ''))
        policy.wait_for_server()
        now = [0]
        runtime = Executor(lambda: now[0], simulated=True, charge_inference_time=False)
        run = runtime.start(policy)
        obs = {'task': task, 'image': np.zeros((16, 16, 3), dtype=np.uint8)}
        got = []
        for k in range(12):  # 1.2 s of episode at 10 fps: 4 chunks with FLUX's 0.3 s horizon (3 with v3's 0.4 s)
            step = run.send(obs)
            runtime.wait(timeout_sec=10)
            step = run.send(obs)
            if step.commands:
                got.append(step.commands['value'])
            now[0] += 100_000_000
        run.close()
        results[task] = got
    except Exception as e:  # noqa: BLE001
        errors.append((task, repr(e)))


threads = [threading.Thread(target=episode, args=(t,)) for t in TASKS * 2]
for t in threads:
    t.start()
for t in threads:
    t.join(120)
time.sleep(1)
ok = True
for task in TASKS:
    want = 'v3' if front.is_molmospaces(task) else 'flux'
    got = results.get(task, [])
    models = {g.split(':')[0] for g in got}
    good = len(got) == 4 and models == {want} and all(g.split(':')[1] == task for g in got)
    ok &= good
    print(f"{'OK ' if good else 'BAD'} {want:4} {task!r}: {len(got)} commands, from {sorted(models)}; first {got[:2]}")
print('errors:', errors)
print('ALL PASS' if ok and not errors else 'FAILED')
sys.stdout.flush(); proc.terminate(); proc.wait(30)
os._exit(0 if ok and not errors else 1)

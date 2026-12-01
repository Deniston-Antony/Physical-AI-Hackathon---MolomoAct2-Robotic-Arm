"""Router v6 front, end to end: real servers (stand-in models) behind it, real clients in front, mixed tasks at once.

Each task comes with the camera size of its simulator: MolmoSpaces renders 624x352, RoboLab and the real robot
1280x720 (the client shrinks it to FLUX's 640x360). v6 sends MolmoSpaces frames to v3 whatever the wording.
ROUTER_SIZE_RULE=0 turns the size rule off (v5's routing, by wording only).
"""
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

MOLMO, LAB = (352, 624), (720, 1280)  # (height, width) of the simulators' camera frames
CASES = {  # task: (frame size, the model v6 must choose)
    'pick up the mug.': (MOLMO, 'v3'),                          # MolmoSpaces standard wording
    'close the drawer.': (MOLMO, 'v3'),
    'Pick up the apple and place it next to the bowl': (MOLMO, 'v3'),
    'put the cube in the bowl': (MOLMO, 'v3'),                  # lab wording in MolmoSpaces: v3 by size (v5: FLUX)
    'close the top drawer': (MOLMO, 'v3'),
    'Take the bananas out': (LAB, 'flux'),                      # RoboLab
    'Put the red BBQ sauce bottles in the grey bin': (LAB, 'flux'),
    'Stack the green block on the red one': (LAB, 'flux'),
    'open the drawer.': (LAB, 'v3'),                            # MolmoSpaces wording always stays on v3
}
if os.environ.get('ROUTER_SIZE_RULE') == '0':
    CASES = {t: (size, 'v3' if front.is_molmospaces(t) else 'flux') for t, (size, _) in CASES.items()}
TASKS = list(CASES)
results, errors = {}, []


def episode(task):
    try:
        policy = RemotePolicy('websocket', wire.HostPortAddress('127.0.0.1', front.FRONT_PORT, wire.SESSION_PATH, ''))
        policy.wait_for_server()
        now = [0]
        runtime = Executor(lambda: now[0], simulated=True, charge_inference_time=False)
        run = runtime.start(policy)
        size = CASES[task][0]
        obs = {'task': task, 'image.wrist': np.zeros((*size, 3), dtype=np.uint8),
               'image.exterior': np.zeros((*size, 3), dtype=np.uint8), 'robot_state.q': np.zeros(7)}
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
    want = CASES[task][1]
    got = results.get(task, [])
    models = {g.split(':')[0] for g in got}
    good = len(got) == 4 and models == {want} and all(g.split(':')[1] == task for g in got)
    ok &= good
    print(f"{'OK ' if good else 'BAD'} {want:4} {task!r}: {len(got)} commands, from {sorted(models)}; first {got[:2]}")
print('errors:', errors)
print('ALL PASS' if ok and not errors else 'FAILED')
sys.stdout.flush(); proc.terminate(); proc.wait(30)
os._exit(0 if ok and not errors else 1)

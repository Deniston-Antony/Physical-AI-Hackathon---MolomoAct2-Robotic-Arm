"""Router v9 front (v3 + pi0.5; FLUX key = pi0.5), end to end: real servers (stand-in models) behind it, real clients in front, mixed tasks at once.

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
MS, RL = 'remote.molmo_spaces.droid', 'remote.robolab.droid'  # positronic's rig descriptors
CASES = {  # task: (frame size, descriptor, the model v8 must choose)
    'pick up the mug.': (MOLMO, MS, 'v3'),                         # MolmoSpaces standard
    'open the wooden table.': (MOLMO, MS, 'flux'),                       # MolmoSpaces standard open: pi0.5 (v9.1)
    'close the dresser.': (MOLMO, MS, 'v3'),                        # MolmoSpaces standard close: v3
    'Pick up the apple and place it next to the bowl': (MOLMO, MS, 'v3'),
    'Put the banana in the basket': (LAB, MS, 'v3'),               # MolmoSpaces lab, pick-and-place onto an object
    'Take the banana out of the bowl': (LAB, MS, 'flux'),          # MolmoSpaces lab, take-out (v7: v3)
    'Move the basket to the right': (LAB, MS, 'flux'),             # MolmoSpaces lab, slide (v7: v3)
    'Put the cup on the table': (LAB, MS, 'flux'),                 # MolmoSpaces lab, onto a surface (v7: v3)
    'Put the banana in the basket ': (LAB, RL, 'flux'),            # the same lab task in RoboLab
    'Put the red BBQ sauce bottles in the grey bin': (LAB, RL, 'flux'),
    'open the drawer.': (LAB, RL, 'flux'),                         # RoboLab rig wins over a MolmoSpaces wording
    'Put the marker in the bag': (LAB, '', 'flux'),                # the real robot: descriptor ''
    'put the cube in the bowl': (MOLMO, None, 'v3'),               # no descriptor: v6's rules (size)
    'Stack the green block on the red one': (LAB, None, 'flux'),   # no descriptor: v6's rules (wording)
    'close the drawer.': (LAB, 'mujoco.franka', 'flux'),           # another named rig: FLUX (v7: v6's rules)
}
if os.environ.get('ROUTER_DESCRIPTOR') == '0':  # v6's routing
    CASES = {t: (size, rig, 'v3' if front.is_molmospaces(t) or front.molmo_frames([(size[1], size[0])]) else 'flux')
             for t, (size, rig, _) in CASES.items()}
TASKS = list(CASES)
results, errors = {}, []


def episode(task):
    try:
        policy = RemotePolicy('websocket', wire.HostPortAddress('127.0.0.1', front.FRONT_PORT, wire.SESSION_PATH, ''))
        policy.wait_for_server()
        now = [0]
        runtime = Executor(lambda: now[0], simulated=True, charge_inference_time=False)
        run = runtime.start(policy)
        size, rig, _ = CASES[task]
        obs = {'task': task, **({'descriptor': rig} if rig is not None else {}), 'image.wrist': np.zeros((*size, 3), dtype=np.uint8),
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
    want = CASES[task][2]
    got = results.get(task, [])
    models = {g.split(':')[0] for g in got}
    # v9: every session runs v3's 0.4 s stack, so 3 chunks in 1.2 s
    good = len(got) == 3 and models == {want} and all(g.split(':')[1] == task for g in got)
    ok &= good
    print(f"{'OK ' if good else 'BAD'} {want:4} {task!r}: {len(got)} commands, from {sorted(models)}; first {got[:2]}")
print('errors:', errors)
print('ALL PASS' if ok and not errors else 'FAILED')
sys.stdout.flush(); proc.terminate(); proc.wait(30)
os._exit(0 if ok and not errors else 1)

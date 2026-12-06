"""v10h's answer slicing on positronic's own wire encoding: FLUX-like answers (27 joint-position commands under an
impedance mode, a gripper target, the server's timing report) packed by positronic.offboard.protocol.serialise,
sliced by the router's result_spans/Plan.answer, read back by positronic's deserialise."""
import importlib.util, sys
import numpy as np
from positronic.offboard.protocol import serialise, deserialise
from positronic.drivers.roboarm import command

spec = importlib.util.spec_from_file_location('front', sys.argv[1]); front = importlib.util.module_from_spec(spec); spec.loader.exec_module(front)
rng = np.random.default_rng(1)
mode = command.Impedance(kq=rng.random(7) * 100, kqd=rng.random(7), kx=rng.random(6) * 1000, kxd=rng.random(6))
for n_actions in (27, 12, 1, 16, 70000):  # 70000: a list with a 32-bit length header
    actions = [{'robot_command': command.JointPosition(rng.normal(size=7), mode), 'target_grip': float(i % 2)}
               for i in range(n_actions)]
    payload = serialise({'result': actions, 'timing': {'decode': 0.001, 'infer': 0.52}})
    start, end, spans = front.result_spans(payload)
    assert len(spans) == n_actions, (len(spans), n_actions)
    for first in sorted(f for f in {0, 1, 10, n_actions // 2, n_actions - 1} if f < n_actions):
        plan = front.Plan(0x2, payload, start, end, spans, 0.0)
        back = deserialise(plan.answer(first))
        assert set(back) == {'result', 'timing'} and back['timing'] == {'decode': 0.001, 'infer': 0.52}
        assert len(back['result']) == n_actions - first
        for a, b in zip(back['result'], actions[first:]):
            assert np.array_equal(a['robot_command'].positions, b['robot_command'].positions)
            assert np.array_equal(a['robot_command'].mode.kq, mode.kq) and a['target_grip'] == b['target_grip']
    print(f'{n_actions} actions, {len(payload)} bytes: slices read back exactly')
err = serialise({'error': 'boom'})
print('error answer:', front.result_spans(err), '| end ack:', front.result_spans(serialise({'session_id': 'x' * 32, 'end_session': True})))

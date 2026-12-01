"""A stand-in model server for the router test: answers each call with 4 commands naming this model and the task."""
import sys

from positronic.offboard.server import PolicyServer
from positronic.offboard.spec import Model, PolicyDeployment
from positronic.policy import Sequential
from positronic.policy.processors import ChunkedSchedule
from positronic.policy.codecs import ResizeMode, TransformImages
from positronic_model_server import server_wire, websocket_wire

name, port = sys.argv[1], int(sys.argv[2])


class Named(Model):
    def __call__(self, obs, *, session_id):
        print(f'[{name}] call session={session_id} task={obs.get("task")!r}', flush=True)
        return [{'value': f'{name}:{obs.get("task")}:{i}'} for i in range(4)]

    def meta(self):
        return {'model_name': name}


horizon = 0.4 if name == 'v3' else 0.3  # v5: the client must use FLUX's stack (0.3 s) for every session
# v6: FLUX's real image setting (640x360, shrink only), so the test sees the images as the router does
pipeline = PolicyDeployment(Sequential(ChunkedSchedule(fps=10, horizon_sec=horizon), TransformImages(640, 360, mode=ResizeMode.BOUND)))
server = PolicyServer(lambda: Named(), pipeline)
server.serve([websocket_wire.WebsocketWire(server_wire.ServedHostPort('127.0.0.1', port))])

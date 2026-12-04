"""CPU check: params_q8.safetensors loads into pi05_droid_jointpos's model structure (keys and shapes) via the patched load."""
import sys, types
sys.modules['openpi.models_pytorch'] = types.ModuleType('openpi.models_pytorch')
sys.modules['openpi.models_pytorch.pi0_pytorch'] = types.ModuleType('openpi.models_pytorch.pi0_pytorch')
import risers_pi05q8 as Q
from openpi.models import pi0_config
import openpi.models.model as _model
cfg = pi0_config.Pi0Config(action_horizon=15, pi05=True)
params = _model.restore_params(sys.argv[1] + '/params')
model = cfg.load(params)
from flax import nnx, traverse_util
st = traverse_util.flatten_dict(nnx.state(model).to_pure_dict())
print('model loaded:', len(st), 'leaves,', sum(isinstance(v, Q.QArray) for v in st.values()), 'int8')

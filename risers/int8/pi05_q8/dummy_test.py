"""CPU check of risers_pi05q8 on openpi's tiny 'dummy' pi0.5: build, quantize, load, sample; compare with bf16."""
import os, sys, types
os.environ['RISERS_PI05_Q8_MIN'] = '1'
sys.modules['openpi.models_pytorch'] = types.ModuleType('openpi.models_pytorch')
sys.modules['openpi.models_pytorch.pi0_pytorch'] = types.ModuleType('openpi.models_pytorch.pi0_pytorch')
import jax, jax.numpy as jnp, numpy as np
from flax import nnx, traverse_util
from openpi.models import pi0_config
import openpi.models.model as _model
cfg = pi0_config.Pi0Config(pi05=True, paligemma_variant='dummy', action_expert_variant='dummy', action_horizon=15)
model = cfg.create(jax.random.key(1))
params = jax.tree.map(lambda x: np.asarray(x.astype(jnp.bfloat16)), nnx.state(model).to_pure_dict())
ref_model = _model.BaseModelConfig.load(cfg, jax.tree.map(jnp.asarray, params))
import risers_pi05q8 as Q
flat, stats = Q.quantize_tree(traverse_util.flatten_dict(params))
print('quantized', stats, [ '/'.join(map(str,k)) for k, v in flat.items() if isinstance(v, Q.QArray)][:6])
qmodel = cfg.load(traverse_util.unflatten_dict(flat))
obs = cfg.fake_obs()
from openpi.shared import nnx_utils
fr = nnx_utils.module_jit(ref_model.sample_actions); fq = nnx_utils.module_jit(qmodel.sample_actions)
a = fr(jax.random.key(0), obs); b = fq(jax.random.key(0), obs); c = fr(jax.random.key(7), obs)
print('actions', a.shape, 'int8 vs bf16', float(jnp.abs(a - b).mean()), 'bf16 seed spread', float(jnp.abs(a - c).mean()))
st = traverse_util.flatten_dict(nnx.state(qmodel).to_pure_dict())
print('leaf types', {type(v).__name__ for v in st.values()}, 'QArray leaves', sum(isinstance(v, Q.QArray) for v in st.values()))
k = ('PaliGemma', 'llm', 'layers', 'mlp', 'gating_einsum')
print('ref nonzero', float(jnp.abs(jnp.asarray(params['PaliGemma']['llm']['layers']['mlp']['gating_einsum'], jnp.float32)).mean()))
print('flat type', type(flat[k]).__name__, 'state type', type(st.get(k)).__name__)
# perturb: zero all quantized weights -> actions must change if QArrays are used
z = {kk: (Q.QArray(jnp.zeros_like(v.q), v.s) if isinstance(v, Q.QArray) else v) for kk, v in flat.items()}
zm = cfg.load(traverse_util.unflatten_dict(z))
d = nnx_utils.module_jit(zm.sample_actions)(jax.random.key(0), obs)
print('zeroed-int8 vs bf16', float(jnp.abs(a - d).mean()))
# control: does the dummy model depend on these weights at all? zero them in bf16 too
zb = {kk: (jnp.zeros_like(jnp.asarray(v)) if Q._is_target(kk, v) else jnp.asarray(v)) for kk, v in traverse_util.flatten_dict(params).items()}
zbm = _model.BaseModelConfig.load(cfg, traverse_util.unflatten_dict(zb))
print('zeroed-bf16 vs bf16', float(jnp.abs(a - nnx_utils.module_jit(zbm.sample_actions)(jax.random.key(0), obs)).mean()))
# with random (non-zero) attention weights, so the layers matter
rnd = {kk: (np.asarray(np.random.default_rng(0).normal(0, 0.05, v.shape), jnp.bfloat16) if Q._is_target(kk, v) else v) for kk, v in traverse_util.flatten_dict(params).items()}
rb = _model.BaseModelConfig.load(cfg, jax.tree.map(jnp.asarray, traverse_util.unflatten_dict(rnd)))
rq_flat, _ = Q.quantize_tree(rnd)
rq = cfg.load(traverse_util.unflatten_dict(rq_flat))
ra = nnx_utils.module_jit(rb.sample_actions)(jax.random.key(0), obs); rqa = nnx_utils.module_jit(rq.sample_actions)(jax.random.key(0), obs)
rc = nnx_utils.module_jit(rb.sample_actions)(jax.random.key(7), obs)
print('random weights: int8 vs bf16', float(jnp.abs(ra - rqa).mean()), 'seed spread', float(jnp.abs(ra - rc).mean()))

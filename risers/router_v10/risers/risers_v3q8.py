"""8-bit weights for MolmoBot-Img-DROID (v3), to free GPU memory for a third model (user's go-ahead 2026-12-03, step 1).

Same method as cosmos_q8/risers/risers_q8.py (tested on Cosmos3: actions moved 0.008 rad): every large nn.Linear of
the LLM blocks (`transformer.blocks.N.`: att_proj, attn_out, ff_proj, ff_out, 3.63B weights) is swapped for Q8Linear
on the meta device, so the GPU never holds its bf16 copy; the checkpoint fills the rest as before; then each skipped
weight is read from the memory-mapped float32 checkpoint and stored on the GPU as int8 with one scale per output row
(symmetric, absmax / 127). Compute stays in bf16 (W8A16). Vision tower, embeddings and the action expert stay bf16.
"""
import time
import torch
import torch.nn.functional as F
from torch import nn

MIN_NUMEL = 1 << 20
PREFIX = 'transformer.blocks.'


def log(msg):
    print(f'[risers-v3q8] {msg}', flush=True)


class Q8Linear(nn.Linear):
    def __init__(self, src: nn.Linear):
        nn.Module.__init__(self)
        self.in_features, self.out_features = src.in_features, src.out_features
        dtype, device = src.weight.dtype, src.weight.device
        self.register_buffer('qweight', torch.empty(self.out_features, self.in_features, dtype=torch.int8, device=device),
                             persistent=False)
        self.register_buffer('qscale', torch.empty(self.out_features, dtype=dtype, device=device), persistent=False)
        self.register_parameter('bias', src.bias)
        self.train(src.training)

    @property
    def weight(self):
        return self.qweight.to(self.qscale.dtype) * self.qscale[:, None]

    def forward(self, x):
        y = F.linear(x, self.qweight.to(x.dtype))  # under autocast both sides run in bf16
        y = y * self.qscale.to(y.dtype)
        if self.bias is not None:
            y = y + self.bias.to(y.dtype)
        return y

    def extra_repr(self):
        return f'in_features={self.in_features}, out_features={self.out_features}, int8 per-row'


def swap_on_meta(model: nn.Module) -> list[str]:
    names = [n for n, m in model.named_modules()
             if type(m) is nn.Linear and n.startswith(PREFIX) and m.weight.numel() >= MIN_NUMEL]
    for n in names:
        parent, _, child = n.rpartition('.')
        setattr(model.get_submodule(parent), child, Q8Linear(model.get_submodule(n)))
    return names


@torch.no_grad()
def install(model: nn.Module, state: dict, names: list[str]) -> float:
    max_err = 0.0
    for n in names:
        mod = model.get_submodule(n)
        w = state[f'{n}.weight'].to(mod.qweight.device, torch.float32)
        assert tuple(w.shape) == tuple(mod.qweight.shape), n
        scale = (w.abs().amax(dim=1) / 127.0).clamp_min(1e-12)
        q = torch.round(w / scale[:, None]).clamp_(-127, 127)
        max_err = max(max_err, ((q * scale[:, None] - w).norm() / w.norm().clamp_min(1e-12)).item())
        mod.qweight.copy_(q.to(torch.int8)); mod.qscale.copy_(scale.to(mod.qscale.dtype))
        del w, q, scale
    torch.cuda.synchronize(); torch.cuda.empty_cache()
    return max_err


def load_q8(wrapper) -> None:
    """Replacement for _MmapCheckpointWrapper._load_checkpoint (same steps, plus the int8 swap)."""
    from pathlib import Path
    from olmo.models.model_config import BaseModelConfig
    t0 = time.monotonic()
    self = wrapper
    self.model_config = BaseModelConfig.load(str(Path(self.checkpoint_path) / 'config.yaml'), key='model')
    self.max_seq_len = self.model_config.llm.max_sequence_length
    self.action_horizon = self.model_config.action_horizon
    self.action_dim = self.model_config.action_dim
    self.n_obs_steps = self.model_config.n_obs_steps
    if self.num_flow_steps is None:
        self.num_flow_steps = self.model_config.flow_matching_num_steps
    if self.states_mode is not None:
        self.model_config.states_mode = self.states_mode
    with torch.device('meta'):
        self.model = self.model_config.build_model()
    self.model.to(torch.bfloat16)
    names = swap_on_meta(self.model)
    self.model.to_empty(device=self.device)
    skipped = {f'{n}.weight' for n in names}
    pre = Path(self.checkpoint_path) / 'model_q8.pt'
    if pre.exists():  # the image ships the int8 weights (convert_v3_q8.py), not the bf16 model.pt
        state = torch.load(pre, map_location='cpu', weights_only=True, mmap=True)
        plain = {k: v for k, v in state.items() if not k.endswith(('.q8', '.q8scale'))}
        missing, unexpected = self.model.load_state_dict(plain, strict=False)
        assert not missing and not unexpected, (missing[:5], unexpected[:5])  # Q8Linear holds no persistent weight
        with torch.no_grad():
            for n in names:
                mod = self.model.get_submodule(n)
                mod.qweight.copy_(state[f'{n}.weight.q8']); mod.qscale.copy_(state[f'{n}.weight.q8scale'])
        torch.cuda.synchronize(); torch.cuda.empty_cache()
        err = -1.0
    else:
        state = torch.load(Path(self.checkpoint_path) / 'model.pt', map_location='cpu', weights_only=True, mmap=True)
        missing, unexpected = self.model.load_state_dict({k: v for k, v in state.items() if k not in skipped}, strict=False)
        assert not missing and not unexpected, (missing[:5], unexpected[:5])
        err = install(self.model, state, names)
    del state
    self.model.eval()
    log(f'{len(names)} linears int8 ({"from model_q8.pt" if err < 0 else f"quantized at load, max relative weight error {err:.4f}"}), load {time.monotonic() - t0:.0f} s, '
        f'GPU allocated {torch.cuda.memory_allocated() / 2**30:.2f} GiB')

import logging
import re
import time
from collections import deque
from pathlib import Path
from typing import Any

import numpy as np
import torch
from olmo.models.model_config import BaseModelConfig
from olmo.models.molmobot.inference_wrapper import SynthManipMolmoInferenceWrapper

from positronic.offboard.spec import Model
from positronic.policy import keys as policy_keys
from positronic.policy.base import Obs
from positronic.policy.codecs import ACTION
from positronic.simulator.molmo_spaces import mapping
from positronic.vendors import molmobot
from positronic.vendors.molmobot import arm
from positronic.vendors.molmobot.steps import steps as task_steps

logger = logging.getLogger(__name__)

STATE_DIM = 8  # [joint_positions(7), grip(1)]
_NUM_JOINTS = 7
_IMAGE_SHAPE = (352, 624, 3)
# MolmoBot's FrankaState8ClampAbsPosConfig: the largest joint step per action, and the gripper command threshold.
_MAX_JOINT_STEP = 0.2
_GRIP_THRESHOLD = 128.0
# An observed grip above this is a gripper that is closed or closing: an open gripper reads 0.
_GRIP_CLOSED_OBS = 0.05
# An observed grip at or above `_EMPTY_GRIP` is a gripper closed on nothing; from `_HOLD_LOW` up to it, a gripper
# that holds something (a thin marker reads up to about 0.95 in RoboLab).
_EMPTY_GRIP = 0.95
_HOLD_LOW = 0.1
# A step of a task of several objects is done when the gripper opens after it held something for this many calls.
_HELD_CALLS = 2
# A close this near a missed close (m: across, and up or down) goes deeper first, over `_DEEPER_ACTIONS` actions; at
# most `_DEEPER_MAX` times in a session.
_MISS_NEAR_XY = 0.06
_MISS_NEAR_Z = 0.08
_DEEPER_ACTIONS = 4
_DEEPER_MAX = 3
# Tasks of a hinge or a slide: no deeper grasp.
_ARTICULATED_TASK = re.compile(r'\s*(?:open|close) the ', re.IGNORECASE)
# The model logs its inference time once per this many calls.
_TIMING_LOG_CALLS = 100
# The exterior camera the model sees: the one in `image.exterior`, or the left or the right shoulder camera.
CAMERAS = ('exterior', 'left', 'right')
# A pick-and-place task in the board wording. MolmoBot's training data says "place it in or on the", with no full stop.
_BOARD_PLACE_TASK = re.compile(r'pick up the (?P<item>.+) and place it on the (?P<target>.+?)\.?', re.IGNORECASE)
# A pick-and-place task in any wording of the board: "on", "in or on" or "next to" the target.
_PLACE_TASK = re.compile(r'pick up the (?P<item>.+?) and place it (?:on|in or on|next to) the .+', re.IGNORECASE)
# A task that moves one object, in the other wordings of RoboLab: "pick up the X and place it" or "put it" anywhere,
# "put the X", "place the X" or "move the X" with a place, and "stack the X on the Y". The item can hold "in the" ("the
# spoon that's in the bowl"), so the place is the last one. A task with two or more items ("and", "or", "then") has
# no single pick part. "away" and "anywhere" after the item are not part of it.
_PICK_THEN_TASK = re.compile(r'pick up the (?P<item>.+?) and (?:place|put) (?:it|them) .+', re.IGNORECASE)
_PUT_TASK = re.compile(
    r'(?:put|place|move|stack) the (?P<item>.+) (?:in|into|on|onto|on top of|inside|behind|in front of|to|'
    r'to the left of|to the right of|next to|outside of|in the center of) (?:the|a) .+',
    re.IGNORECASE,
)
_ITEM_TAIL = re.compile(r' (?:away|anywhere)$', re.IGNORECASE)
_MANY_ITEMS = re.compile(r'\b(?:and|or|then)\b', re.IGNORECASE)
# An arm whose joints stay in a range this small (rad) over the observations of `still_calls` calls is still.
_STILL_RAD = 0.02
# Close tasks: the push starts when the gripper stays in this range (m) over the last `_SLOW_CALLS` + 1 observations.
_SLOW_M = 0.05
_SLOW_CALLS = 3
# Each push moves the closed gripper this far per action (m), for this many calls, then the model gets this many calls.
_PUSH_STEP_M = 0.008
_PUSH_CALLS = 3
_REST_CALLS = 4
_PUSH_ATTEMPTS = 3
# The gripper axis gives the push direction while its height part is below this; else the push goes away from the base.
_STEEP_AXIS = 0.7
_CLOSE_TASK = re.compile(r'\s*close the ', re.IGNORECASE)


def warm_observation() -> dict[str, Any]:
    """Zero-filled inputs one inference can run on, so the model's first-call cost is paid before it serves."""
    return {
        molmobot.IMAGES: [np.zeros(_IMAGE_SHAPE, dtype=np.uint8) for _ in range(3)],
        molmobot.STATE: np.zeros(STATE_DIM, dtype=np.float32),
        molmobot.TASK: '',
    }


class _MmapCheckpointWrapper(SynthManipMolmoInferenceWrapper):
    """The upstream wrapper, with the float32 checkpoint read through a memory map into the bfloat16 model.

    The upstream load reads the whole 20 GB checkpoint into RAM first.
    """

    def _load_checkpoint(self) -> None:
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
        self.model.to_empty(device=self.device)
        state = torch.load(Path(self.checkpoint_path) / 'model.pt', map_location='cpu', weights_only=True, mmap=True)
        self.model.load_state_dict(state, strict=True)
        del state
        self.model.eval()


def _white_lean(img: np.ndarray) -> float:
    """How much more of the lower right than of the lower left is near-white: the robot base at the home pose."""
    h, w, _ = img.shape
    rgb = np.asarray(img, dtype=np.int16)
    white = (rgb.min(axis=2) > 170) & (rgb.max(axis=2) - rgb.min(axis=2) < 30)
    lower = white[h // 2 :]
    return float(lower[:, 2 * w // 3 :].mean() - lower[:, : w // 3].mean())


def exterior_side(exterior: np.ndarray, exterior_2: np.ndarray) -> str:
    """The shoulder of the camera in ``exterior``, from frames of both shoulder cameras at the home pose.

    The left shoulder camera sees the robot base in the lower right of its image. About 94% right on 119 local
    episodes.
    """
    return 'left' if _white_lean(exterior) > _white_lean(exterior_2) else 'right'


def training_wording(task: str) -> str:
    """The task in the wording of MolmoBot's pick-and-place training data, or the task as it is."""
    match = _BOARD_PLACE_TASK.fullmatch(task.strip())
    if match is None:
        return task
    return f'Pick up the {match["item"]} and place it in or on the {match["target"]}'


def push_direction(joints: np.ndarray, attempt: int) -> np.ndarray:
    """A level unit push direction in the base frame: the gripper axis, or away from the base on odd attempts."""
    pose = arm.gripper_pose(joints)
    axis, away = pose[:3, 2].copy(), pose[:3, 3].copy()
    use_axis = attempt % 2 == 0 and abs(axis[2]) < _STEEP_AXIS
    direction = axis if use_axis else away
    direction[2] = 0.0
    return direction / max(float(np.linalg.norm(direction)), 1e-6)


def pick_part(task: str) -> str | None:
    """The pick part of a pick-and-place task in the wording of a pick task, or None for other tasks."""
    match = _PLACE_TASK.fullmatch(task.strip())
    if match is not None:
        return f'pick up the {match["item"]}.'
    task = task.strip().rstrip('.').strip()
    match = _PICK_THEN_TASK.fullmatch(task) or _PUT_TASK.fullmatch(task)
    if match is None or _MANY_ITEMS.search(match['item']):
        return None
    return f'pick up the {_ITEM_TAIL.sub("", match["item"])}.'


def limit_chunk(chunk: np.ndarray, joints: np.ndarray) -> np.ndarray:
    """Scale each joint step to ``_MAX_JOINT_STEP`` and turn the gripper command into a closure of 0 or 1."""
    out = np.asarray(chunk, dtype=np.float32).copy()
    reference = np.asarray(joints, dtype=np.float32)
    for action in out:
        step = action[:_NUM_JOINTS] - reference
        scale = np.max(np.abs(step)) / _MAX_JOINT_STEP
        if scale > 1:
            step /= scale
        action[:_NUM_JOINTS] = reference + step
        action[_NUM_JOINTS] = 1.0 if action[_NUM_JOINTS] > _GRIP_THRESHOLD else 0.0
        reference = action[:_NUM_JOINTS]
    return out


def hold_grip(raw: np.ndarray, closed: bool, release_below: float) -> np.ndarray:
    """Gripper closures of 0 or 1: close above ``_GRIP_THRESHOLD``, and open again only below ``release_below``."""
    out = np.empty(len(raw), dtype=np.float32)
    for i, value in enumerate(raw):
        closed = bool(value > (release_below if closed else _GRIP_THRESHOLD))
        out[i] = float(closed)
    return out


class MolmoBotModel(Model):
    """MolmoBot on the GPU, with the previous call's camera frames kept per session.

    The observation holds both shoulder cameras and the wrist camera; the model sees one shoulder camera and the
    wrist camera. A checkpoint with ``n_obs_steps=2`` takes two frames per camera. The previous call is one
    executed chunk earlier, which is the frame gap the checkpoint trained on when a chunk executes
    ``obs_step_delta`` actions.
    """

    def __init__(
        self,
        checkpoint_dir: str,
        *,
        num_flow_steps: int | None = None,
        skip_actions: int = 0,
        camera: str = 'exterior',
        grip_release_below: float | None = None,
        training_wording: bool = False,
        still_calls: int | None = None,
        reword_tasks: bool = False,
        split_tasks: bool = False,
        miss_deeper_m: float | None = None,
        close_votes: int | None = None,
        close_push_after: int | None = None,
    ):
        """``skip_actions`` drops that many actions from the start of each chunk after a session's first one.

        A schedule that requests the next chunk when the current one starts plays it one chunk after its
        observation, so the robot has passed the chunk's first actions by then. ``camera`` is one of ``CAMERAS``;
        a shoulder is picked once per session, from its first observation. With ``grip_release_below``, a closed
        gripper opens only when the model's gripper value is below it (the model's range is 0 to 255). With
        ``training_wording``, the model gets each task in the wording of its training data. With ``still_calls``,
        the model gets only the pick part of a pick-and-place task while the gripper is open, from the call where
        the arm has been still for ``still_calls`` calls.
        """
        if camera not in CAMERAS:
            raise ValueError(f'camera must be one of {CAMERAS}, got {camera!r}')
        if grip_release_below is not None and not 0 <= grip_release_below < _GRIP_THRESHOLD:
            raise ValueError(f'grip_release_below must be in [0, {_GRIP_THRESHOLD}), got {grip_release_below}')
        if still_calls is not None and still_calls < 1:
            raise ValueError(f'still_calls must be at least 1, got {still_calls}')
        if split_tasks and not reword_tasks:
            raise ValueError('split_tasks needs reword_tasks: the steps are in the training wording')
        if miss_deeper_m is not None and not 0 < miss_deeper_m <= 0.05:
            raise ValueError(f'miss_deeper_m must be in (0, 0.05], got {miss_deeper_m}')
        if close_votes is not None and close_votes not in (2, 3, 4, 5):
            raise ValueError(f'close_votes must be 2 to 5, got {close_votes}')
        if close_push_after is not None and close_push_after < _SLOW_CALLS:
            raise ValueError(f'close_push_after must be at least {_SLOW_CALLS}, got {close_push_after}')
        if not torch.cuda.is_available():
            raise RuntimeError('MolmoBot found no CUDA GPU.')
        self._agent = _MmapCheckpointWrapper(checkpoint_dir, num_flow_steps=num_flow_steps, states_mode='cross_attn')
        if self._agent.n_obs_steps not in (1, 2):
            raise ValueError(
                f'MolmoBot serves 1 or 2 frames per camera, the checkpoint takes {self._agent.n_obs_steps}'
            )
        if not 0 <= skip_actions < self._agent.action_horizon:
            raise ValueError(f'skip_actions must be in [0, {self._agent.action_horizon}), got {skip_actions}')
        self._skip_actions = skip_actions
        self._camera = camera
        self._grip_release_below = grip_release_below
        self._training_wording = training_wording
        self._still_calls = still_calls
        self._reword_tasks = reword_tasks
        self._split_tasks = split_tasks
        self._miss_deeper_m = miss_deeper_m
        self._close_votes = close_votes
        self._close_push_after = close_push_after
        self._close: dict[str, _ClosePlan] = {}
        self._steps: dict[str, list[str]] = {}
        self._step_index: dict[str, int] = {}
        self._held: dict[str, int] = {}
        self._last_grip: dict[str, float] = {}
        self._misses: dict[str, list[np.ndarray]] = {}
        self._deeper_count: dict[str, int] = {}
        self._rule_counts = {'next step': 0, 'deeper': 0, 'votes': 0, 'vote kept the close': 0}
        self._recent_joints: dict[str, deque[np.ndarray]] = {}
        self._picking: set[str] = set()
        self._infer_ms: list[float] = []
        self._use_exterior_2: dict[str, bool] = {}
        self._previous_images: dict[str, list[np.ndarray]] = {}
        name = Path(checkpoint_dir).name
        self._meta = {policy_keys.TYPE: 'molmobot', 'model_id': name, policy_keys.CHECKPOINT_ID: name}

    def __call__(self, obs: Obs, *, session_id: str) -> list[dict[str, Any]]:
        exterior, exterior_2, wrist = obs[molmobot.IMAGES]
        if session_id not in self._use_exterior_2:
            # The router reads this line to choose the model of the run (see router_image/front.py).
            logger.info(f'ROUTER_TASK {obs.get(molmobot.TASK, "")!r}')
            self._use_exterior_2[session_id] = (
                self._camera != 'exterior' and exterior_side(exterior, exterior_2) != self._camera
            )
        images = [exterior_2 if self._use_exterior_2[session_id] else exterior, wrist]
        previous = self._previous_images.get(session_id)
        self._previous_images[session_id] = images
        if self._agent.n_obs_steps == 2 and previous is not None:
            images = [frame for pair in zip(previous, images, strict=True) for frame in pair]
        state = np.asarray(obs[molmobot.STATE], dtype=np.float32)
        joints = state[:_NUM_JOINTS]
        model_state = np.append(joints, state[_NUM_JOINTS] * mapping.GRIPPER_QPOS_CLOSED).astype(np.float32)
        closed = state[_NUM_JOINTS] > _GRIP_CLOSED_OBS
        grip = float(state[_NUM_JOINTS])
        raw_task = obs.get(molmobot.TASK, '')
        if self._close_push_after is not None and _CLOSE_TASK.match(raw_task):
            plan = self._close.setdefault(session_id, _ClosePlan(self._close_push_after))
            pushed = plan.next_chunk(joints, self._agent.action_horizon, session_id)
            if pushed is not None:
                self._rule_counts['close push'] = self._rule_counts.get('close push', 0) + 1
                if previous is not None:
                    pushed = pushed[self._skip_actions :]
                return [{ACTION: action} for action in pushed]
        self._note_miss(joints, grip, session_id)
        task = self._task(self._current_step(raw_task, grip, session_id), joints, closed, session_id)
        later = previous is not None
        start = time.perf_counter()
        chunk = self._agent.get_action_chunk(images=images, task_description=task, state=model_state)
        if self._close_votes is not None and not closed:
            chunk = self._voted(chunk, images, task, model_state, later, session_id)
        self._log_timing((time.perf_counter() - start) * 1000)
        actions = limit_chunk(chunk, joints)
        if self._grip_release_below is not None:
            actions[:, _NUM_JOINTS] = hold_grip(chunk[:, _NUM_JOINTS], closed, self._grip_release_below)
        if self._miss_deeper_m is not None and not closed and not _ARTICULATED_TASK.match(raw_task):
            actions = self._deeper_close(actions, joints, later, session_id)
        if later:
            actions = actions[self._skip_actions :]
        return [{ACTION: action} for action in actions]

    def _current_step(self, task: str, grip: float, session_id: str) -> str:
        """The task in the training wording, or the step of a task of several objects that the robot is at."""
        if not self._reword_tasks:
            return task
        plan = self._steps.get(session_id)
        if plan is None:
            plan = self._steps[session_id] = task_steps(task, self._split_tasks)
            self._step_index[session_id] = 0
            self._held[session_id] = 0
            if plan != [task]:
                logger.info(f'Session {session_id}: task {task!r} as {plan}')
        index = self._step_index[session_id]
        if len(plan) > 1:
            if _HOLD_LOW <= grip < _EMPTY_GRIP:
                self._held[session_id] += 1
            elif grip < _HOLD_LOW:
                if self._held[session_id] >= _HELD_CALLS and index + 1 < len(plan):
                    index = self._step_index[session_id] = index + 1
                    self._picking.discard(session_id)
                    self._recent_joints.pop(session_id, None)
                    self._rule_counts['next step'] += 1
                    logger.info(f'Session {session_id}: the gripper let go, next step {plan[index]!r}')
                self._held[session_id] = 0
        return plan[index]

    def _note_miss(self, joints: np.ndarray, grip: float, session_id: str) -> None:
        """Keep the gripper position of each close on nothing."""
        if self._miss_deeper_m is None:
            return
        last = self._last_grip.get(session_id, 0.0)
        self._last_grip[session_id] = grip
        if grip >= _EMPTY_GRIP > last:
            self._misses.setdefault(session_id, []).append(arm.gripper_pose(joints)[:3, 3].copy())

    def _closes(self, chunk: np.ndarray, later: bool) -> bool:
        """True when the actions of a model chunk that the robot plays close the gripper."""
        return bool((np.asarray(chunk)[self._skip_actions if later else 0 :, _NUM_JOINTS] > _GRIP_THRESHOLD).any())

    def _voted(
        self, chunk: np.ndarray, images: list, task: str, state: np.ndarray, later: bool, session_id: str
    ) -> np.ndarray:
        """A chunk that closes an open gripper only when most of ``close_votes`` chunks of the observation close it."""
        if not self._closes(chunk, later):
            return chunk
        others = [
            self._agent.get_action_chunk(images=images, task_description=task, state=state)
            for _ in range(self._close_votes - 1)
        ]
        votes = 1 + sum(self._closes(other, later) for other in others)
        self._rule_counts['votes'] += 1
        if 2 * votes > self._close_votes:
            self._rule_counts['vote kept the close'] += 1
            return chunk
        return next(other for other in others if not self._closes(other, later))

    def _deeper_close(self, actions: np.ndarray, joints: np.ndarray, later: bool, session_id: str) -> np.ndarray:
        """Actions that move the gripper ``miss_deeper_m`` lower before a close near a missed close."""
        start = self._skip_actions if later else 0
        closes = actions[start:, _NUM_JOINTS] > 0.5
        misses = self._misses.get(session_id)
        if not closes.any() or not misses or self._deeper_count.get(session_id, 0) >= _DEEPER_MAX:
            return actions
        first = start + int(np.argmax(closes))
        at = arm.gripper_pose(actions[first, :_NUM_JOINTS])[:3, 3]
        near = [
            k for k, miss in enumerate(misses)
            if np.linalg.norm(at[:2] - miss[:2]) < _MISS_NEAR_XY and abs(at[2] - miss[2]) < _MISS_NEAR_Z
        ]
        if not near:
            return actions
        misses.pop(near[0])
        self._deeper_count[session_id] = self._deeper_count.get(session_id, 0) + 1
        self._rule_counts['deeper'] += 1
        before = actions[first - 1, :_NUM_JOINTS] if first > 0 else joints
        down = arm.straight_move(before, np.array([0.0, 0.0, -self._miss_deeper_m / _DEEPER_ACTIONS]), _DEEPER_ACTIONS)
        out = actions.copy()
        count = min(_DEEPER_ACTIONS, len(out) - first)
        out[first : first + count, :_NUM_JOINTS] = down[:count]
        out[first : first + count, _NUM_JOINTS] = 0.0
        out[first + count :, :_NUM_JOINTS] = down[count - 1]
        out[first + count :, _NUM_JOINTS] = 1.0
        logger.info(f'Session {session_id}: a close near a miss goes {self._miss_deeper_m * 100:.0f} cm deeper first')
        return out

    def _task(self, task: str, joints: np.ndarray, closed: bool, session_id: str) -> str:
        pick = pick_part(task) if self._still_calls is not None else None
        if pick is not None:
            recent = self._recent_joints.setdefault(session_id, deque(maxlen=self._still_calls + 1))
            recent.append(joints.copy())
            if closed:
                self._picking.discard(session_id)
            elif session_id not in self._picking and len(recent) == recent.maxlen:
                if np.ptp(np.stack(recent), axis=0).max() < _STILL_RAD:
                    self._picking.add(session_id)
                    logger.info(f'Session {session_id}: the arm is still and the gripper is open, task now {pick!r}')
            if session_id in self._picking:
                return pick
        return training_wording(task) if self._training_wording else task

    def _log_timing(self, ms: float) -> None:
        self._infer_ms.append(ms)
        if len(self._infer_ms) == _TIMING_LOG_CALLS:
            p50, p95 = np.percentile(self._infer_ms, [50, 95])
            logger.info(f'MolmoBot inference over {_TIMING_LOG_CALLS} calls: p50 {p50:.0f} ms, p95 {p95:.0f} ms')
            logger.info(f'Rules so far: {self._rule_counts}')
            self._infer_ms.clear()

    def end_session(self, session_id: str) -> None:
        self._previous_images.pop(session_id, None)
        self._use_exterior_2.pop(session_id, None)
        self._recent_joints.pop(session_id, None)
        self._picking.discard(session_id)
        self._close.pop(session_id, None)
        for state in (self._steps, self._step_index, self._held, self._last_grip, self._misses, self._deeper_count):
            state.pop(session_id, None)

    def meta(self) -> dict[str, Any]:
        return self._meta

    def close(self):
        if self._agent is not None:
            del self._agent
            self._agent = None
            torch.cuda.empty_cache()


class _ClosePlan:
    """The push schedule of one close-task session: model calls, then pushes when the arm is slow."""

    def __init__(self, push_after: int):
        self._push_after = push_after
        self._calls = 0
        self._recent: deque[np.ndarray] = deque(maxlen=_SLOW_CALLS + 1)
        self._push_left = 0
        self._rest_left = 0
        self._attempt = 0
        self._direction = np.zeros(3)

    def next_chunk(self, joints: np.ndarray, horizon: int, session_id: str) -> np.ndarray | None:
        """The pushed actions (joints and a closed gripper) for this call, or None when the model acts."""
        self._calls += 1
        self._recent.append(arm.gripper_pose(joints)[:3, 3])
        if self._push_left == 0:
            if self._rest_left > 0:
                self._rest_left -= 1
                return None
            slow = len(self._recent) == self._recent.maxlen and np.ptp(np.stack(self._recent), axis=0).max() < _SLOW_M
            if self._calls <= self._push_after or self._attempt >= _PUSH_ATTEMPTS or not slow:
                return None
            self._direction = push_direction(joints, self._attempt)
            self._attempt += 1
            self._push_left = _PUSH_CALLS
            logger.info(
                f'Session {session_id}: close push starts (attempt {self._attempt}, call {self._calls}, '
                f'direction {np.round(self._direction, 2).tolist()})'
            )
        self._push_left -= 1
        if self._push_left == 0:
            self._rest_left = _REST_CALLS
            self._recent.clear()
        moves = arm.straight_move(joints, _PUSH_STEP_M * self._direction, horizon)
        return np.concatenate([moves, np.ones((horizon, 1))], axis=1).astype(np.float32)

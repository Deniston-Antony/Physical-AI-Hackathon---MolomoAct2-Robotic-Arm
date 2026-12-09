"""Local check of the InSync RoboLab planner (insync-robotics/robolab-qwen35-insync-planner-pi05) on real board frames.

For a few RoboLab lab episodes of v10e (board, 4 Dec), takes the exterior and wrist frames at several moments, asks
the planner for the next sub-task with InSync's own prompt (common/prompts.py, v1_freeform: history exterior frames,
then the current exterior and wrist frames, text last; thinking off, greedy) and prints the instruction and the time
per decision. 640x360 board frames are upscaled to 1280x720 as the planner was trained on (current frames) and the
history frames resized to 320 px wide.

Usage: python planner_check.py <planner dir> <attempts dir> [episodes] [moments_s]
Run with the MolmoBot venv (transformers 5.11, torch 2.7) on the RTX 4070.
"""
import glob
import json
import os
import sys
import time

import av
import torch
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from insync_prompts import SYSTEM_PROMPT, next_action_parser_v1_freeform, next_action_template_v1_freeform  # noqa: E402

model_dir, attempts = sys.argv[1], sys.argv[2]
EPISODES = int(sys.argv[3]) if len(sys.argv) > 3 else 4
MOMENTS = [float(x) for x in (sys.argv[4] if len(sys.argv) > 4 else '0,10,20,30').split(',')]


def frame_at(path: str, t: float) -> Image.Image:
    with av.open(path) as c:
        s = c.streams.video[0]
        best = None
        for f in c.decode(s):
            best = f
            if f.time is not None and f.time >= t:
                break
        return best.to_image()


t0 = time.time()
proc = AutoProcessor.from_pretrained(model_dir)
model = AutoModelForImageTextToText.from_pretrained(model_dir, dtype=torch.bfloat16, device_map='cuda')
model.eval()
print(f'loaded in {time.time() - t0:.1f} s; GPU {torch.cuda.memory_allocated() / 2**30:.2f} GiB', flush=True)

done = 0
for d in sorted(glob.glob(os.path.join(attempts, '*')), key=lambda p: int(os.path.basename(p)) if os.path.basename(p).isdigit() else 0):
    st = glob.glob(os.path.join(d, '**', 'static.json'), recursive=True)
    if not st:
        continue
    ep = os.path.dirname(st[0])
    meta = json.load(open(st[0]))
    goal = meta.get('task')
    ext, wrist = os.path.join(ep, 'image.exterior.mp4'), os.path.join(ep, 'image.wrist.mp4')
    if not (goal and os.path.exists(ext) and os.path.exists(wrist)):
        continue
    print(f'\n== attempt {os.path.basename(d)}: {goal!r} (board success {meta.get("eval.success")})', flush=True)
    history = []
    for t in MOMENTS:
        cur_e = frame_at(ext, t).resize((1280, 720))
        cur_w = frame_at(wrist, t).resize((1280, 720))
        imgs = history[-5:] + [cur_e, cur_w]
        content = [{'type': 'image', 'image': im} for im in imgs]
        content.append({'type': 'text', 'text': next_action_template_v1_freeform(goal, len(history[-5:]))})
        msgs = [{'role': 'system', 'content': [{'type': 'text', 'text': SYSTEM_PROMPT}]}, {'role': 'user', 'content': content}]
        inputs = proc.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True, return_dict=True,
                                          return_tensors='pt', enable_thinking=False).to('cuda')
        torch.cuda.synchronize()
        t1 = time.time()
        with torch.no_grad():
            out = model.generate(**inputs, max_new_tokens=256, do_sample=False)
        torch.cuda.synchronize()
        dt = time.time() - t1
        text = proc.decode(out[0, inputs['input_ids'].shape[1]:], skip_special_tokens=True)
        instr, fb, md = next_action_parser_v1_freeform(text, fallback=goal)
        print(f'  t={t:>4.0f} s  {dt:5.2f} s  {inputs["input_ids"].shape[1]} prompt tokens  '
              f'{"FALLBACK " if fb else ""}-> {instr!r}', flush=True)
        if md:
            print(f'           progress: {md.get("progress")!r}', flush=True)
        history.append(frame_at(ext, t).resize((320, 180)))
    print(f'  peak GPU {torch.cuda.max_memory_allocated() / 2**30:.2f} GiB', flush=True)
    done += 1
    if done >= EPISODES:
        break

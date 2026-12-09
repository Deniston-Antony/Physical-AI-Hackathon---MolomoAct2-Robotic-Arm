"""InSync planner server for the Risers router (v10l, 6 Dec 2026).

Serves insync-robotics/robolab-qwen35-insync-planner-pi05 (Qwen3.5-4B, bf16) over a Unix socket
(multiprocessing.connection, stdlib only on the client side). The pi0.5 server sends one request per decision:

  {'goal': str, 'ext': (h, w, 3) uint8 array, 'wrist': (h, w, 3) uint8 array, 'hist': [(h, w, 3) uint8 arrays]}

and gets back {'instruction': str, 'fallback': bool, 'progress': str, 'dt': float}. The prompt is InSync's own
(insync_prompts.py, v1_freeform: up to 5 past exterior frames at 320x180, then the current exterior and wrist frames
at PLANNER_W x PLANNER_H, default 1280x720 as in training; thinking off, greedy decoding). One request at a time.

Env: PLANNER_DIR (model folder), PLANNER_SOCK (default /tmp/risers_planner.sock), PLANNER_W/PLANNER_H.
Run with a python that has torch and transformers >= 5.10.
"""
import logging
import os
import sys
import time
from multiprocessing.connection import Listener
from threading import Thread

import numpy as np
import torch
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from insync_prompts import SYSTEM_PROMPT, next_action_parser_v1_freeform, next_action_template_v1_freeform  # noqa: E402

DIR = os.environ.get('PLANNER_DIR', '/opt/insync_planner')
SOCK = os.environ.get('PLANNER_SOCK', '/tmp/risers_planner.sock')
W, H = int(os.environ.get('PLANNER_W', '1280')), int(os.environ.get('PLANNER_H', '720'))
AUTH = b'risers-planner'

logging.basicConfig(level=logging.INFO, format='%(asctime)s [planner] %(message)s', datefmt='%H:%M:%S')
log = logging.getLogger('planner')


def load():
    t0 = time.time()
    proc = AutoProcessor.from_pretrained(DIR)
    model = AutoModelForImageTextToText.from_pretrained(DIR, dtype=torch.bfloat16, device_map='cuda')
    model.eval()
    log.info('loaded %s in %.1f s; GPU %.2f GiB', DIR, time.time() - t0, torch.cuda.memory_allocated() / 2**30)
    return proc, model


def img(a, size) -> Image.Image:
    return Image.fromarray(np.asarray(a, dtype=np.uint8)).convert('RGB').resize(size)


def decide(proc, model, req: dict) -> dict:
    t0 = time.time()
    goal = req['goal']
    hist = [img(h, (320, 180)) for h in req.get('hist', [])][-5:]
    imgs = hist + [img(req['ext'], (W, H)), img(req['wrist'], (W, H))]
    content = [{'type': 'image', 'image': im} for im in imgs]
    content.append({'type': 'text', 'text': next_action_template_v1_freeform(goal, len(hist))})
    msgs = [{'role': 'system', 'content': [{'type': 'text', 'text': SYSTEM_PROMPT}]},
            {'role': 'user', 'content': content}]
    inputs = proc.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True, return_dict=True,
                                      return_tensors='pt', enable_thinking=False).to('cuda')
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=256, do_sample=False)
    text = proc.decode(out[0, inputs['input_ids'].shape[1]:], skip_special_tokens=True)
    instr, fb, md = next_action_parser_v1_freeform(text, fallback=goal)
    return {'instruction': instr, 'fallback': bool(fb), 'progress': (md or {}).get('progress', ''),
            'dt': time.time() - t0}


def warm(proc, model):
    z = np.zeros((360, 640, 3), np.uint8)
    r = decide(proc, model, {'goal': 'pick up the cube', 'ext': z, 'wrist': z, 'hist': []})
    log.info('warm-up decision in %.2f s; peak GPU %.2f GiB', r['dt'], torch.cuda.max_memory_allocated() / 2**30)


def main():
    proc, model = load()
    warm(proc, model)
    if os.path.exists(SOCK):
        os.unlink(SOCK)
    listener = Listener(SOCK, family='AF_UNIX', authkey=AUTH)
    log.info('ready on %s', SOCK)
    import threading
    lock = threading.Lock()  # one decision on the GPU at a time

    def client(conn):
        try:
            while True:
                req = conn.recv()
                try:
                    with lock:
                        res = decide(proc, model, req)
                    log.info('%.2f s %r -> %r', res['dt'], req['goal'][:60], res['instruction'][:80])
                except Exception as e:  # never kill the connection over one bad request
                    log.warning('decision failed: %r', e)
                    res = {'instruction': req.get('goal', ''), 'fallback': True, 'progress': '', 'dt': 0.0,
                           'error': repr(e)}
                conn.send(res)
        except (EOFError, OSError):
            pass
        finally:
            conn.close()

    while True:
        Thread(target=client, args=(listener.accept(),), daemon=True).start()


if __name__ == '__main__':
    main()

"""Figures for the team-by-team report (reads results/*.json written by analysis.py and own_holds.py).

Colours are one entity each across the whole report: the compared team (or "other teams") = C1 blue,
The Risers (us) = C2 orange, our older run v10e = C3 aqua, baselines and neutral parts = grey.
Usage: python3 figures.py   ->  report/figures/*.png
"""
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'report'))
import plot_style as S  # noqa: E402

S.setup(os.path.join(HERE, 'report', 'figures'))
R = os.path.join(HERE, 'results')
US = 'd2504d'
EVALS = ['molmo.stage_2', 'molmo.lab_v5', 'robolab.stage_2', 'robolab.lab_v5']
SET = {'molmo.stage_2': 'MS standard', 'molmo.lab_v5': 'MS lab', 'robolab.stage_2': 'RL standard',
       'robolab.lab_v5': 'RL lab'}
LIGHT = '#d9d8d2'   # "neither solved" and other quiet fills
DARK = '#6f6e69'    # "both solved"

ts = json.load(open(os.path.join(R, 'team_stats.json')))
tasks = json.load(open(os.path.join(R, 'tasks.json')))
own = json.load(open(os.path.join(R, 'own_runs.json')))
ranked = sorted([v | {'tag': k} for k, v in ts.items() if not v['baseline']], key=lambda v: v['rank'])
base = sorted([v | {'tag': k} for k, v in ts.items() if v['baseline']], key=lambda v: -v['total'])
above = [t for t in ranked if t['tag'] != US]


def short(name, n=18):
    return name if len(name) <= n else name[:n - 1] + '…'


def label_of(t):
    return f"{t['rank']}. {short(t['name'])}" if t['rank'] else f"{short(t['name'])} (baseline)"


# ---------------------------------------------------------------- 1. board
def fig_board():
    rows = ranked + base
    fig, ax = plt.subplots(figsize=(7.4, 6.2))
    y = np.arange(len(rows))[::-1]
    for yi, t in zip(y, rows):
        c = S.C2 if t['tag'] == US else (S.MUTED if t['baseline'] else S.C1)
        ax.barh(yi, t['total'], color=c, height=0.62)
        ax.text(t['total'] + 0.006, yi, f"{t['total']:.3f}", va='center', fontsize=7.5, color=S.INK_2, zorder=4,
                bbox=dict(fc=S.SURFACE, ec='none', pad=0.6))
    ax.set_yticks(y, [label_of(t) for t in rows], fontsize=7.8)
    for lab, t in zip(ax.get_yticklabels(), rows):
        if t['tag'] == US:
            lab.set_fontweight('bold')
    ax.axvline(ranked[9]['total'], color=S.TRUTH, lw=0.9, ls='--', zorder=1)
    ax.text(ranked[9]['total'] + 0.004, y[-1] - 0.2, '10th place', fontsize=7.5, color=S.INK_2, va='bottom')
    ax.set_xlim(0, 0.8)
    ax.set_xlabel('board total (mean of MolmoSpaces and RoboLab score)')
    ax.grid(axis='y', visible=False)
    ax.set_title('Stage-2 board, final entries, 9 December 2026')
    S.save(fig, 'board')


# ---------------------------------------------------------------- 2. success per set
def fig_heatmap():
    rows = ranked + base
    M = np.array([[t['sets'][ev]['rate'] for ev in EVALS] for t in rows])
    cmap = LinearSegmentedColormap.from_list('blue', ['#f3f7fd'] + S.RAMP)
    fig, ax = plt.subplots(figsize=(6.2, 7.0))
    ax.imshow(M, cmap=cmap, vmin=0.05, vmax=0.85, aspect='auto')
    for i, t in enumerate(rows):
        for j, ev in enumerate(EVALS):
            s = t['sets'][ev]
            ax.text(j, i, f"{s['success']}/{s['n']}", ha='center', va='center', fontsize=7.4,
                    color='white' if M[i, j] > 0.5 else S.INK)
    ax.set_xticks(range(4), [SET[ev] for ev in EVALS])
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(rows)), [label_of(t) for t in rows], fontsize=7.6)
    for lab, t in zip(ax.get_yticklabels(), rows):
        if t['tag'] == US:
            lab.set_fontweight('bold')
            lab.set_color(S.C2)
    ax.grid(False)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_title('Episodes solved per test set (darker = more; RL standard on the board also gives part credit)',
                 pad=24, fontsize=9)
    S.save(fig, 'heatmap')


# ---------------------------------------------------------------- 3. task types: top 5 vs ranks 6-21 vs us
def pooled(teams, ev, ty):
    s = n = 0
    for t in teams:
        a, b = t['sets'][ev]['by_type'].get(ty, [0, 0])
        s, n = s + a, n + b
    return s / n if n else np.nan


def fig_types():
    fig, axs = plt.subplots(2, 2, figsize=(7.4, 6.4))
    top5 = [t for t in ranked if t['rank'] <= 5]
    mid = [t for t in ranked if 5 < t['rank'] <= 21 and t['tag'] != US]
    us = [ts[US]]
    for ax, ev in zip(axs.flat, EVALS):
        types = sorted(ts[US]['sets'][ev]['by_type'], key=lambda ty: -pooled(top5, ev, ty) + pooled(us, ev, ty))
        y = np.arange(len(types))[::-1]
        h = 0.26
        for k, (grp, c, lab) in enumerate([(top5, S.C1, 'ranks 1–5'), (mid, S.RAMP[0], 'ranks 6–21'),
                                           (us, S.C2, 'The Risers (v10l)')]):
            v = [pooled(grp, ev, ty) for ty in types]
            ax.barh(y + (1 - k) * h, v, height=h * 0.92, color=c, label=lab)
        ax.set_yticks(y, [f"{ty} ({ts[US]['sets'][ev]['by_type'][ty][1]})" for ty in types], fontsize=7.6)
        ax.set_xlim(0, 1)
        ax.set_title(SET[ev], fontsize=9.5)
        ax.grid(axis='y', visible=False)
        ax.set_xlabel('share solved', fontsize=8)
    h_, l_ = axs[0, 0].get_legend_handles_labels()
    fig.legend(h_, l_, loc='lower center', ncol=3, fontsize=8, bbox_to_anchor=(0.5, -0.01))
    fig.suptitle('Success by task type (number of tasks in brackets); biggest gap to the top 5 first',
                 x=0.01, ha='left', fontsize=10, fontweight='bold', color=S.INK)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    S.save(fig, 'types')


# ---------------------------------------------------------------- 4. which tasks we lose: by how many teams solve them
def fig_difficulty():
    fig, axs = plt.subplots(1, 4, figsize=(7.4, 2.7), sharey=True)
    bins = [(0, 4), (5, 9), (10, 14), (15, 21)]
    for ax, ev in zip(axs, EVALS):
        tl = [t for t in tasks if t['eval'] == ev]
        # solved_by counts the 22 ranked rows incl. us; take us out
        won = [sum(1 for t in tl if lo <= t['solved_by'] - (t['us'] == 'Success') <= hi and t['us'] == 'Success')
               for lo, hi in bins]
        lost = [sum(1 for t in tl if lo <= t['solved_by'] - (t['us'] == 'Success') <= hi and t['us'] != 'Success')
                for lo, hi in bins]
        x = np.arange(len(bins))
        ax.bar(x, won, color=S.C2, width=0.7, label='we solved')
        ax.bar(x, lost, bottom=won, color=LIGHT, width=0.7, label='we failed', edgecolor=S.SURFACE, linewidth=1)
        for xi, (a, b) in enumerate(zip(won, lost)):
            if b:
                ax.text(xi, a + b + 0.4, str(b), ha='center', fontsize=7.5, color=S.INK_2)
        ax.set_xticks(x, [f'{lo}–{hi}' for lo, hi in bins], fontsize=7.4)
        ax.set_title(SET[ev], fontsize=9)
        ax.grid(axis='x', visible=False)
        ax.set_xlabel('teams of 21 that solve it', fontsize=7.5)
    axs[0].set_ylabel('tasks')
    axs[0].legend(fontsize=7.2, loc='upper left')
    fig.suptitle('How easy are the tasks we fail? (number above a bar = tasks we failed)', x=0.01, ha='left',
                 fontsize=10, fontweight='bold', color=S.INK)
    fig.tight_layout()
    S.save(fig, 'difficulty')


# ---------------------------------------------------------------- 5. movement measures against the score
def spearman(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = ~(np.isnan(a) | np.isnan(b))
    ra, rb = np.argsort(np.argsort(a[ok])), np.argsort(np.argsort(b[ok]))
    return float(np.corrcoef(ra, rb)[0, 1])


def fig_measures():
    keys = [('time_used_share', 'time used on a success (share of limit)'),
            ('first_move_s', 'first arm motion (s)'),
            ('move_share', 'share of the active time the arm moves'),
            ('pauses_per_min', 'pauses ≥ 0.5 s per minute')]
    fig, axs = plt.subplots(2, 2, figsize=(7.4, 5.6))
    rows = ranked + base
    for ax, (k, lab) in zip(axs.flat, keys):
        x = [t['ms_all'][k] if t['ms_all'][k] is not None else np.nan for t in rows]
        y = [t['ms_all']['rate'] for t in rows]
        for xi, yi, t in zip(x, y, rows):
            c = S.C2 if t['tag'] == US else (S.MUTED if t['baseline'] else S.C1)
            ax.plot(xi, yi, 'o', color=c, ms=6 if t['tag'] == US else 4.5, mec=S.SURFACE, mew=0.8,
                    zorder=5 if t['tag'] == US else 3)
        iu = [i for i, t in enumerate(rows) if t['tag'] == US][0]
        ax.annotate('us', (x[iu], y[iu]), xytext=(6, -10), textcoords='offset points', fontsize=7.5,
                    color=S.INK_2)
        ax.set_xlabel(lab, fontsize=8)
        ax.set_ylabel('MolmoSpaces share solved', fontsize=8)
        nr = len(ranked)  # correlation over the 22 ranked teams only (baselines are not trying to win)
        ax.set_title(f'rank correlation, 22 teams: {spearman(x[:nr], y[:nr]):+.2f}', fontsize=8.5,
                     fontweight='normal', color=S.INK_2)
    fig.suptitle('MolmoSpaces (both sets): how each team moves, against how much it solves\n'
                 'blue = ranks 1–21, orange = us, grey = baselines', x=0.01, ha='left', fontsize=9.5,
                 fontweight='bold', color=S.INK)
    fig.tight_layout()
    S.save(fig, 'measures')


# ---------------------------------------------------------------- 6. our wait time: v10e vs v10l
def fig_holds():
    fig, axs = plt.subplots(1, 2, figsize=(7.4, 2.7))
    x = np.arange(4)
    for ax, key, lab, scale, fmt in [(axs[0], 'hold_share', 'share of the episode the robot waits', 1, '{:.2f}'),
                                     (axs[1], 'hold_max_ms_median', 'longest wait in an episode (median, s)',
                                      1e-3, '{:.1f}')]:
        for k, (run, c, name) in enumerate([('v10e', S.C3, 'v10e (4 Dec, no planner)'),
                                            ('v10l', S.C2, 'v10l (6 Dec, planner)')]):
            v = [own[run][ev][key] * scale for ev in EVALS]
            ax.bar(x + (k - 0.5) * 0.36, v, width=0.34, color=c, label=name)
            for xi, vi in zip(x, v):
                ax.text(xi + (k - 0.5) * 0.36, vi, fmt.format(vi), ha='center', va='bottom', fontsize=7,
                        color=S.INK_2)
        ax.set_xticks(x, [SET[ev] for ev in EVALS], fontsize=7.8)
        ax.set_title(lab, fontsize=9)
        ax.grid(axis='x', visible=False)
    axs[0].legend(fontsize=7.5, loc='upper left')
    axs[0].set_ylim(0, 0.78)
    fig.tight_layout()
    S.save(fig, 'holds')


# ---------------------------------------------------------------- 7. motion over time, one task, leader vs us
def fig_timeline(tag, ev, i_them, i_us, task, name, out):
    th = 0.22 if ev.startswith('molmo') else 0.50
    fig, axs = plt.subplots(2, 1, figsize=(7.4, 2.9), sharex=True)
    for ax, (tg, idx, c, lab) in zip(axs, [(tag, i_them, S.C1, name), (US, i_us, S.C2, 'The Risers (v10l)')]):
        w = np.load(os.path.join(R, 'energy', f'{tg}.{ev}.npz'))[f'w{idx}'].astype(float)
        t = np.arange(len(w)) / 15
        ax.fill_between(t, 0, w, color=c, alpha=0.25, lw=0)
        ax.plot(t, w, color=c, lw=0.8)
        ax.axhline(th, color=S.TRUTH, lw=0.8, ls='--')
        ax.set_ylim(0, max(np.percentile(w, 99), th * 3))
        ax.set_ylabel('wrist motion', fontsize=7.5)
        ax.text(0.995, 0.92, f'{lab}: {len(w) / 15:.0f} s', transform=ax.transAxes, ha='right', va='top',
                fontsize=8, color=S.INK, zorder=6, bbox=dict(fc=S.SURFACE, ec=S.AXIS, pad=2))
    axs[1].set_xlabel('time (s); dashed line = still threshold (below it the arm is still)')
    axs[0].set_title(f'"{task}" ({SET[ev]})', fontsize=9)
    fig.tight_layout()
    S.save(fig, out)


# ---------------------------------------------------------------- 8. one figure per team
def fig_team(t):
    h = json.load(open(os.path.join(R, 'h2h', f"{t['tag']}.json")))
    fig, axs = plt.subplots(1, 3, figsize=(7.6, 2.5), gridspec_kw={'width_ratios': [1, 1.25, 1]})
    x = np.arange(4)
    # a) solved per set
    ax = axs[0]
    for k, (tt, c) in enumerate([(t, S.C1), (ts[US] | {'tag': US}, S.C2)]):
        v = [tt['sets'][ev]['success'] for ev in EVALS]
        ax.bar(x + (k - 0.5) * 0.38, v, width=0.36, color=c)
        for xi, vi in zip(x, v):
            ax.text(xi + (k - 0.5) * 0.38, vi + 0.5, str(vi), ha='center', fontsize=6.5, color=S.INK_2)
    ax.set_xticks(x, ['MS std', 'MS lab', 'RL std', 'RL lab'], fontsize=7)
    ax.set_title('episodes solved', fontsize=8.5)
    ax.grid(axis='x', visible=False)
    # b) head to head per set
    ax = axs[1]
    order = [('only them', S.C1), ('both', DARK), ('only us', S.C2), ('neither', LIGHT)]
    yy = np.arange(4)[::-1]
    for yi, ev in zip(yy, EVALS):
        c = h['sets'][ev]['counts']
        left = 0
        for k, col in order:
            v = c.get(k, 0)
            ax.barh(yi, v, left=left, color=col, height=0.6, edgecolor=S.SURFACE, linewidth=1)
            if v >= 3:
                ax.text(left + v / 2, yi, str(v), ha='center', va='center', fontsize=6.5,
                        color='white' if col in (S.C1, DARK, S.C2) else S.INK)
            left += v
    ax.set_yticks(yy, ['MS std', 'MS lab', 'RL std', 'RL lab'], fontsize=7)
    ax.set_title('same task, both runs', fontsize=8.5)
    ax.grid(axis='y', visible=False)
    from matplotlib.patches import Patch
    ax.legend([Patch(color=c) for _, c in order], [f'{k}' for k, _ in order], fontsize=6.2, ncol=4,
              loc='upper center', bbox_to_anchor=(0.5, -0.1), handlelength=1, columnspacing=0.8)
    # c) median time to a success
    ax = axs[2]
    for k, (tt, c) in enumerate([(t, S.C1), (ts[US], S.C2)]):
        v = [tt['sets'][ev]['time_to_success_s'] or 0 for ev in EVALS]
        ax.bar(x + (k - 0.5) * 0.38, v, width=0.36, color=c)
    ax.set_xticks(x, ['MS std', 'MS lab', 'RL std', 'RL lab'], fontsize=7)
    ax.set_title('median time to a success (s)', fontsize=8.5)
    ax.grid(axis='x', visible=False)
    fig.suptitle(f"{t['rank']}. {t['name']} (blue, {t['total']:.3f})  vs  The Risers (orange, "
                 f"{ts[US]['total']:.3f})", x=0.01, ha='left', fontsize=9, fontweight='bold', color=S.INK)
    fig.tight_layout()
    S.save(fig, f"team_{t['rank']:02d}")


if __name__ == '__main__':
    fig_board()
    fig_heatmap()
    fig_types()
    fig_difficulty()
    fig_measures()
    fig_holds()
    for t in above:
        fig_team(t)
    # leader vs us on the task of the first frame sheet
    lead = ranked[0]
    h = json.load(open(os.path.join(R, 'h2h', f"{lead['tag']}.json")))
    r = [r for r in h['sets']['molmo.lab_v5']['tasks'] if r['task'].startswith('Put the banana in the basket')]
    if r:
        r = r[0]
        fig_timeline(lead['tag'], 'molmo.lab_v5', r['them_index'], r['us_index'], r['task'], lead['name'],
                     'timeline_banana')
    print('figures in', S.FIG_DIR)

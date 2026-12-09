"""One plotting style for every figure of a technical report.

Usage:
    import plot_style as S
    S.setup(fig_dir)                       # once per script
    fig, ax = plt.subplots(figsize=(7.4, 2.6))
    ax.plot(t, truth, color=S.TRUTH, lw=S.LW_TRUTH, label='ground truth')
    ax.plot(t, est, color=S.C1, label='estimate')
    S.save(fig, 'name')                    # -> fig_dir/name.png

Rules that keep figures readable:
  - colour = entity, fixed across ALL figures (write the mapping in the report once);
    ground truth / reference is the neutral TRUTH ink, never a series colour
  - categorical slots in order C1, C2, C3 (C4 only for lines, never next to C2 in scatters)
  - an ordered magnitude (e.g. a parameter sweep) uses one RAMP, light = small, dark = large
  - one unit per y-axis: different units -> separate panels, never a twin axis
  - legend for >= 2 series, placed where it covers no data; text never in a series colour
  - break lines at +-pi jumps of wrapped angles (see break_wraps)
"""
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

SURFACE, INK, INK_2, MUTED = '#fcfcfb', '#0b0b0b', '#52514e', '#898781'
GRID, AXIS = '#e1e0d9', '#c3c2b7'
C1, C2, C3, C4 = '#2a78d6', '#eb6834', '#1baf7a', '#eda100'     # blue, orange, aqua, yellow
RED = '#e34948'
TRUTH = '#3d3c39'
RAMP = ['#86b6ef', '#5598e7', '#2a78d6', '#1c5cab', '#104281']
LW, LW_TRUTH = 1.5, 2.2

FIG_DIR = Path('figures')


def setup(fig_dir=None):
    global FIG_DIR
    if fig_dir is not None:
        FIG_DIR = Path(fig_dir)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        'figure.facecolor': SURFACE, 'axes.facecolor': SURFACE, 'savefig.facecolor': SURFACE,
        'font.family': 'DejaVu Sans', 'font.size': 9, 'mathtext.fontset': 'dejavusans',
        'axes.edgecolor': AXIS, 'axes.linewidth': 0.8, 'axes.labelcolor': INK_2,
        'axes.titlecolor': INK, 'axes.titlesize': 10, 'axes.titleweight': 'bold',
        'axes.titlelocation': 'left', 'axes.spines.top': False, 'axes.spines.right': False,
        'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.6, 'grid.linestyle': '-',
        'xtick.color': MUTED, 'ytick.color': MUTED, 'xtick.labelcolor': INK_2,
        'ytick.labelcolor': INK_2, 'legend.frameon': False, 'legend.fontsize': 8.5,
        'legend.labelcolor': INK_2, 'lines.linewidth': LW, 'lines.solid_capstyle': 'round',
        'figure.dpi': 110, 'savefig.dpi': 220, 'savefig.bbox': 'tight'})


def save(fig, name):
    path = FIG_DIR / f'{name}.png'
    fig.savefig(path)
    plt.close(fig)
    return path


def end_dot(ax, x, y, color, size=6):
    """Marker with a surface-coloured ring so it stays visible on top of lines."""
    ax.plot([x], [y], 'o', color=color, ms=size, mec=SURFACE, mew=1.5, zorder=5)


def break_wraps(t, a, scale=None):
    """Insert NaN where a wrapped angle jumps by more than pi (no vertical lines)."""
    a = np.asarray(a, float)
    jumps = np.where(np.abs(np.diff(a)) > np.pi)[0] + 1
    t2, a2 = np.insert(t, jumps, np.nan), np.insert(a, jumps, np.nan)
    return t2, (scale(a2) if scale else a2)


GRAPHVIZ_STYLE = '''
  bgcolor="#fcfcfb";
  node [shape=box, style="rounded,filled", fontname="DejaVu Sans", fontsize=11,
        color="#c3c2b7", fillcolor="#ffffff", fontcolor="#0b0b0b", margin="0.18,0.08"];
  edge [color="#52514e", arrowsize=0.7, fontname="DejaVu Sans", fontsize=9, fontcolor="#52514e"];
'''
"""Paste into a `digraph G { rankdir=TB; ... }` block. Highlight the core step with
fillcolor="#e8f1fc", color="#2a78d6", penwidth=1.6; inputs/outputs with fillcolor="#f0efec".
Render: dot -Tpng -Gdpi=200 diagram.dot -o diagram.png"""

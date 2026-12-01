"""Sort the stage-2 tasks of 24-26 November into task types and write the README tables.

Run in this folder: python3 categorise_tasks.py > tables.md
Inputs: the result.json of each board part (<submission>.<part>.json).
"""
import collections
import json
import re

V5, OLD, BEST = '3075221bae52755', '54b53f6160020c28', '7ccfcc0950bd4651'


def per_task(sub, part):
    return json.load(open(f'{sub}.{part}.json'))['scores']['per_task']


def snake(name):
    return re.sub(r'(?<!^)(?=[A-Z])', '_', name.replace('Task', '')).lower()


MANUAL = {'cubes_and_blocks_in_bin': 'Several objects into a bin or box',
          'yellow_and_white_objects_in_bin': 'Several objects into a bin or box',
          'move_banana_to_bagel_plate': 'Pick and place into or onto'}


def category(n):
    n = n.lower()
    if n in MANUAL:
        return MANUAL[n]
    if 'then' in n or 'add' in n:
        return 'Two steps ("A, then B")'
    if 'drawer' in n:
        return 'Drawers'
    if 'stack' in n:
        return 'Stack or unstack'
    if any(w in n for w in ('flip', 'reorient', 'turn_')):
        return 'Flip, turn or reorient'
    if 'lid' in n or 'open_the' in n or 'open_book' in n:
        return 'Lid off, open a book'
    if n.startswith('move_') or 'forward' in n:
        return 'Slide left, right or forward'
    if any(w in n for w in ('behind', 'front_of', 'left_of', 'beside', 'center', 'next_to', 'right_of')):
        return 'Spatial placement'
    if any(w in n for w in ('bin', 'pail', 'crate', 'packing', 'all_', 'items', 'objects', 'dishes', 'condiments',
                            'electronics', 'snacks', 'utensils', 'fruits', 'two_mugs', 'bananas', 'recycle')):
        return 'Several objects into a bin or box'
    if any(w in n for w in ('out_of', 'off_', 'onto_table', 'to_table', 'on_table', 'from_')):
        return 'Take out, or onto the table'
    return 'Pick and place into or onto'


MOLMO_SETS = {
    'FrankaPickHardBench': 'Pick up one object', 'FrankaPickDroidMiniBench': 'Pick up one object',
    'FrankaPickandPlaceHardBench': 'Pick and place into or onto',
    'FrankaPickandPlaceDroidMiniBench': 'Pick and place into or onto',
    'FrankaPickandPlaceColorHardBench': 'Pick and place into or onto',
    'FrankaPickandPlaceNextToHardBench': 'Spatial placement',
    'FrankaCloseHardBench': 'Close', 'FrankaCloseDataGenConfig': 'Close',
    'FrankaOpenHardBench': 'Open', 'FrankaOpenDataGenConfig': 'Open',
}


def mark(v, partial=True):
    if v is None:
        return '–'
    if v['successes']:
        return '✓'
    s = v.get('mean_subtask_score')
    return f'{s:.2f}' if partial and s else '✗'


def table_by_category(rows, cols):
    """rows: (category, [result per column]); a result is 0/1 or None. Prints successes/episodes per column."""
    g = collections.defaultdict(lambda: [[0, 0] for _ in cols])
    for c, rs in rows:
        for i, r in enumerate(rs):
            if r is not None:
                g[c][i][0] += r
                g[c][i][1] += 1
    print('| Category | ' + ' | '.join(cols) + ' |')
    print('|---|' + '---|' * len(cols))
    tot = [[0, 0] for _ in cols]
    for c, v in sorted(g.items(), key=lambda x: -x[1][0][1]):
        print(f'| {c} | ' + ' | '.join(f'{a}/{b}' if b else '–' for a, b in v) + ' |')
        for i, (a, b) in enumerate(v):
            tot[i][0] += a
            tot[i][1] += b
    print('| **Total** | ' + ' | '.join(f'**{a}/{b}**' for a, b in tot) + ' |\n')


# MolmoSpaces standard: the 50 episodes are in the old 320, so the earlier submissions ran them too.
ms5, ms_old, ms_best = per_task(V5, 'molmo.stage_2'), per_task(OLD, 'molmo.competition_v2'), per_task(BEST, 'molmo.competition_v2')
print('#### MolmoSpaces standard: by task type, the same 50 episodes\n')
table_by_category([(MOLMO_SETS[k.split('/')[2]], [ms_best[k]['successes'], ms_old[k]['successes'], ms5[k]['successes']])
                   for k in ms5], ['19 Nov router (v3)', '25 Nov router (v3)', '**26 Nov v5 (v3)**'])
print('Full 320 episodes of the old board, by task type (for the earlier submissions only):\n')
table_by_category([(MOLMO_SETS[k.split('/')[2]], [ms_best[k]['successes'], ms_old[k]['successes']]) for k in ms_old],
                  ['19 Nov router', '25 Nov router'])

# RoboLab standard: 17 tasks were also on the old 40-task board.
rs5, rl_old, rl_best = per_task(V5, 'robolab.stage_2'), per_task(OLD, 'robolab.competition_40'), per_task(BEST, 'robolab.competition_40')
print('#### RoboLab standard: by task type, the 17 tasks that were also on the old board\n')
table_by_category([(category(snake(k)), [rl_best[k]['successes'], rl_old[k]['successes'], rs5[k]['successes']])
                   for k in rs5 if k in rl_old], ['19 Nov router (bf16 FLUX)', '25 Nov router (v3)', '**26 Nov v5 (8-bit FLUX)**'])
print('Full old 40-task board, by task type (earlier submissions only):\n')
table_by_category([(category(snake(k)), [rl_best[k]['successes'], rl_old[k]['successes']]) for k in rl_old],
                  ['19 Nov router (bf16 FLUX)', '25 Nov router (v3)'])

print('#### v5 on every part of the new board, by task type\n')
rl5 = per_task(V5, 'robolab.lab_v5')
ml5 = per_task(V5, 'molmo.lab_v5')
allrows = []
for k, v in ms5.items():
    allrows.append((MOLMO_SETS[k.split('/')[2]], [v['successes'], None, None, None]))
for k, v in ml5.items():
    allrows.append((category(k.split('/')[2].replace('DroidTask_', '')), [None, v['successes'], None, None]))
for k, v in rs5.items():
    allrows.append((category(snake(k)), [None, None, v['successes'], None]))
for k, v in rl5.items():
    allrows.append((category(snake(k)), [None, None, None, v['successes']]))
table_by_category(allrows, ['MolmoSpaces standard', 'MolmoSpaces lab', 'RoboLab standard', 'RoboLab lab'])

# Every task.
print('#### Every task of the new board\n')
print('✓ done; ✗ failed; a number is RoboLab\'s partial credit (share of the task done); – not on that board.\n')
print('**RoboLab standard (50 tasks; 17 were also on the old board)**\n')
print('| Task | Type | New? | 19 Nov | 25 Nov | **v5** |\n|---|---|---|---|---|---|')
for k in sorted(rs5, key=lambda k: (category(snake(k)), k)):
    print(f'| {k.replace("Task", "")} | {category(snake(k))} | {"" if k in rl_old else "new"} | '
          f'{mark(rl_best.get(k))} | {mark(rl_old.get(k))} | **{mark(rs5[k])}** |')
print()
print('**RoboLab lab (55 tasks, all new)** and **MolmoSpaces lab (55 tasks, all new)**: the same DROID-style tasks in two '
      'simulators; – means the task is in only one of them.\n')
alias = lambda n: n.replace('the_', '')
rl_lab = {alias(snake(k)): v for k, v in rl5.items()}
ms_lab = {alias(k.split('/')[2].replace('DroidTask_', '')): v for k, v in ml5.items()}
print('| Task | Type | RoboLab lab | MolmoSpaces lab |\n|---|---|---|---|')
for n in sorted(set(rl_lab) | set(ms_lab), key=lambda n: (category(n), n)):
    print(f'| {n.replace("_", " ")} | {category(n)} | {mark(rl_lab.get(n))} | {mark(ms_lab.get(n), False)} |')
print()
print('**MolmoSpaces standard (50 episodes, all also on the old board)**: by task set\n')
print('| Set | Type | Episodes | 19 Nov | 25 Nov | **v5** |\n|---|---|---|---|---|---|')
sets = collections.defaultdict(lambda: [0, 0, 0, 0])
for k in ms5:
    s = k.split('/')[2]
    sets[s][0] += ms_best[k]['successes']; sets[s][1] += ms_old[k]['successes']; sets[s][2] += ms5[k]['successes']; sets[s][3] += 1
for s, (a, b, c, n) in sorted(sets.items(), key=lambda x: (MOLMO_SETS[x[0]], x[0])):
    print(f'| {s.replace("Franka", "")} | {MOLMO_SETS[s]} | {n} | {a}/{n} | {b}/{n} | **{c}/{n}** |')

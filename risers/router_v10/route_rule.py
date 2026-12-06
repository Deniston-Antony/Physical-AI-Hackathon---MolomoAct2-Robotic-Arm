"""Which model a task belongs to.

is_molmospaces: MolmoSpaces (the Franka benchmarks of the platform) words its standard tasks in these forms:
  'pick up the X.'                                   'open the X.'   'close the X.'
  'pick up the X and place it on the Y.'
  'Pick up the X and place it in or on the Y'        'Pick up the X and place it next to the Y'

v3_skill (v8): a MolmoSpaces task that MolmoBot (v3) learned: the wordings above, or a pick-and-place of one object
into, onto or next to another object, in any wording that v3's own rewording (v3_steps.steps, a copy of
positronic/vendors/molmobot/steps.py from the v3 image) turns into its training wording. Not v3's: a place on a
surface (the table, a counter, the floor) or into a drawer, a slide ("move the X to the right"), a take-out
("remove the X from the Y"), a flip, several objects, two steps. Our own board run of v7 (30 Nov, every MolmoSpaces
task on v3): 11 of the 14 pick-and-place tasks of the MolmoSpaces lab set solved, 1 of the 41 others; FLUX solved
about 13 of those others in each of our runs v5, v5 and v6.
"""
import re

from v3_steps import steps

_MOLMO = [
    re.compile(r'^pick up the [^.]+\.$'),
    re.compile(r'^(open|close) the [^.]+\.$'),
    re.compile(r'^pick up the [^.]+ and place it on the [^.]+\.$'),
    re.compile(r'^Pick up the .+ and place it (in or on|next to) the [^.]+$'),
]
# A pick-and-place in v3's training wording, as v3_steps writes it.
_V3_PLACE = re.compile(r'pick up the (?P<item>.+) and place it (?:in or on|on|next to) the (?P<target>.+?)\.?',
                       re.IGNORECASE)
# A target that is a surface or a drawer, not an object.
_SURFACE = re.compile(r'\b(?:table|tabletop|counter|countertop|floor|ground|desk|drawer)s?\b', re.IGNORECASE)


def is_molmospaces(task: str) -> bool:
    t = task.strip()
    return any(p.match(t) for p in _MOLMO)


_OPEN = re.compile(r'^open the [^.]+\.$')
# v9.2: a pick-up of one object in any case, with or without the full stop, with 'the', 'a' or 'an'
# ("Pick up the spoon.", "pick up a spoon", "PICK UP THE SPOON"). v9.1 sent every one of these but the exact
# 'pick up the X.' to pi0.5, which solved 0 of 18 MolmoSpaces pick-ups. Not a pick-up from somewhere ("from",
# "out of", "off": a take-out, 0 of 15 on v3) and not one with a second part (" and ", a comma, "then").
_PICK_ONE = re.compile(r'pick up (?:the|a|an) (?!.*\b(?:from|out of|off|and|then)\b)[^,]+', re.IGNORECASE)


def _plain(task: str) -> str:
    return ' '.join(task.strip().rstrip('.').split())


def v3_skill(task: str) -> bool:
    """True for a MolmoSpaces task of a skill v3 learned (see the module docstring). v9.1: 'open the X.' is not
    v3's: v3 opened 2 of 24 over our six board runs, stock pi0.5 2 of 4. 'close the X.' stays v3's (about 3.5 of 4).
    v9.2: a pick-up of one object is v3's in any wording (_PICK_ONE), also after v3's rewording ("Grab the X" ->
    'pick up the X.'). v3's own rewording (v3_steps) already reads these case-insensitively."""
    if _OPEN.match(task.strip()):
        return False
    if is_molmospaces(task):
        return True
    out = steps(task, split=False)
    if len(out) != 1:
        return False
    if _PICK_ONE.fullmatch(_plain(task)) or _PICK_ONE.fullmatch(_plain(out[0])):
        return True
    m = _V3_PLACE.fullmatch(out[0].strip())
    return m is not None and not _SURFACE.search(m['target'])

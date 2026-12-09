"""Task type of a board task text, per board part."""
import re


def task_type(part: str, text: str) -> str:
    t = text.strip().lower()
    if part == 'molmo.stage_2':
        if t.startswith('open '):
            return 'open'
        if t.startswith('close '):
            return 'close'
        if 'next to' in t:
            return 'place next to'
        if ' and place it ' in t:
            # the long-description tasks start with a capital P and name colours and shapes
            return 'place (long description)' if text[0] == 'P' else 'pick and place'
        return 'pick up'
    if part in ('molmo.lab_v5', 'robolab.lab_v5'):
        if re.search(r'\bthen\b', t):
            return 'two steps'
        if 'drawer' in t:
            return 'drawer'
        if re.match(r'(flip|turn|stack|unstack|open the book)', t):
            return 'flip / stack'
        if t.startswith('move the '):
            return 'slide'
        if (t.startswith(('remove', 'take')) or ' from the ' in t or ' out of ' in t
                or re.search(r'on the table$', t)):
            return 'take out'
        return 'pick and place'
    if part == 'robolab.stage_2':
        if re.search(r'\bthen\b| or ', t):
            return 'then / or'
        if re.search(r'stack|upright', t):
            return 'stack / reorient'
        if re.search(r'\ball\b|pack|sort|\(\d\)|put away|bananas|bottles|cartons|devices|dishware|things|objects|snacks|hammers|condiments|canned', t):
            return 'several objects'
        if re.search(r'left of|behind|in front of|center of', t):
            return 'spatial'
        if t.startswith('pick up') and ' and ' not in t:
            return 'pick up'
        return 'pick and place'
    raise ValueError(part)

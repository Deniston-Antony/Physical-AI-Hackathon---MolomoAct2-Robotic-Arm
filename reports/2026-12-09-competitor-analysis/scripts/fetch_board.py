"""Save the public competition leaderboards (tag competition.phail.ai): the list, each board with its rows, and the
episodes and progress panels of each board. No API key is used (public reads).
Usage: <positronic python> fetch_board.py <out_dir>"""
import json, os, sys
from platform_client.client import PlatformClient

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
c = PlatformClient(api_key=None) if 'api_key' in PlatformClient.__init__.__code__.co_varnames else PlatformClient()
dump = lambda m: json.loads(m.model_dump_json(by_alias=True))
lst = dump(c.list_leaderboards('competition.phail.ai'))
json.dump(lst, open(os.path.join(out, 'leaderboards_list.json'), 'w'), indent=1)
items = lst.get('leaderboards') or lst.get('items') or []
print('leaderboards:', [(b.get('slug'), b.get('title')) for b in items])
for b in items:
    slug = b.get('slug') or b.get('leaderboard')
    for name, fn in (('board', c.get_leaderboard), ('episodes', c.leaderboard_episodes), ('progress', c.leaderboard_progress)):
        try:
            d = dump(fn(slug))
            json.dump(d, open(os.path.join(out, f'{slug}.{name}.json'), 'w'))
            print(slug, name, 'ok', len(json.dumps(d)) // 1024, 'KiB')
        except Exception as e:
            print(slug, name, 'FAILED', repr(e)[:200])

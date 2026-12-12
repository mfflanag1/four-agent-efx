"""Provoke specific failures in both proof checks, without modifying the table."""
import json
from pathlib import Path
import grid
import verify

root = Path(__file__).resolve().parent
tests = []

def rejects(name, call, expected=None):
    try:
        call()
    except ValueError as error:
        if expected and expected not in str(error):
            raise RuntimeError('unexpected rejection', name, error) from error
        tests.append(name)
    else:
        raise RuntimeError('incorrectly accepted', name)

# An allocation satisfying ordinary EFX need not support a new cheap removal.
words = ['0', '0', '88', '88']
verify.check(words, 8)
grid.check_piles(words, 8, 'ordinary')
rejects('false protection (primary)', lambda: verify.check(words, 15))
rejects('false protection (grid)', lambda: grid.check_piles(words, 15, 'obligation'), 'force')
# Price-dependent templates cease to work if assigned to the opposite half.
for (inv, f), (axis, left, right) in verify.pairs.items():
    for side, text in enumerate((left, right)):
        rejects(f'wrong half, size {sum(inv)}, side {side}',
                lambda: verify.check(text.split(), f, axis, 1 - side))
        ends = [(0, 2)] * 4
        ends[axis] = (1-side, 2-side)
        rejects(f'wrong interval (grid), size {sum(inv)}, side {side}',
                lambda: grid.check_piles(text.split(), f, 'half', ends), 'deletion')

# Independent checker first validates all witnesses. Delete the certificate
# that restores universality after a third mask of four all-high items.
keys, _ = grid.read_table((root/'universal.txt').read_bytes())
repair = verify.canonical([4 if m == 0 else 3 if m == 6 else 5 if m == 9 else 0
                           for m in verify.MASKS], 15)
raw = (tuple(repair[0]), repair[1])
if raw not in keys:
    raise RuntimeError('no target for corruption')
keys.remove(raw)
rejects('omitted third-mask repair (primary)',
        lambda: verify.cover({(bytes(v), f) for v, f in keys}), 'missing repair')
rejects('omitted third-mask repair (grid)', lambda: grid.grid(keys),
        'unexpected uncovered set')
print(json.dumps(dict(rejected=len(tests), controls=tests), indent=2))

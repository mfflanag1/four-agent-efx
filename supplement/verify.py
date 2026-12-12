"""Exact proof checker for EFX for four agents with personalized bi-valued costs.

Usage: python3 -B verify.py [universal.txt]. No solver, allocator or generator
is imported. Masks are written in hex, the obligation set in decimal.
"""
import hashlib
import json
import sys
from itertools import permutations
from pathlib import Path

DIGITS = '012345689ac'
MASKS = tuple(int(c, 16) for c in DIGITS)
N = 15
# Keys use the inventory in digit order, followed by the obligation mask.
def key(items, force):
    return (bytes(items.count(c) for c in DIGITS), force)

# Every tuple gives the distinguished row (zero based), then the two
# allocations for x <= 1/2 and x >= 1/2 respectively.
pairs = {
    key('66699999', 9): (3, '99 66 6 999', '99 69 69 69'),
    key('666669999999', N): (1, '99 6669 669 999', '999 669 666 999'),
}

def require(ok, *context):
    if not ok:
        raise ValueError(context)

def check(words, force, split=None, side=0):
    require(len(words) == 4 and all(words) and 0 <= force <= N, words, force)
    items = ''.join(words)
    require(set(items) <= set(DIGITS), items)
    piles = [[int(c, 16) for c in word] for word in words]
    for i in range(4):
        # Prices in doubled units. Each owner's comparisons use only x_i.
        high = [sum(not (s & (1 << i)) for s in w) for w in piles]
        for x in ((side, side + 1) if i == split else (0, 2)):
            costs = [2 * h + x * (len(w) - h) for h, w in zip(high, piles)]
            loss = x if high[i] < len(piles[i]) or force & (1 << i) else 2
            require(costs[i] - loss <= min(costs), words, force, i, x)
    return key(items, force)

# The action sends original positions to new positions simultaneously for
# every item mask and for the obligation mask.
actions = []
for bits in permutations((1, 2, 4, 8)):
    image = tuple(sum(bits[i] for i in range(4) if s & (1 << i)) for s in range(16))
    source = tuple(MASKS.index(image.index(m)) for m in MASKS)
    actions.append((source, image))

def canonical(v, f):
    return min((bytes(v[j] for j in order), image[f]) for order, image in actions)

def union(family):
    result = 0
    for s in family:
        result |= s
    return result

def families():
    for k in range(1 << 10):
        family = {s for i, s in enumerate(MASKS[1:]) if k & (1 << i)}
        force = union(family)
        if all(union(family - {s}) != force for s in family):
            yield family, force

def cover(keys):
    minimal = list(families())
    marks = bytearray(4 ** 11)
    direct = other = small = checks = repairs = 0
    used, gaps = set(), set()
    for code in range(len(marks)):
        if marks[code]:
            continue
        # First unmarked element is lexicographically first in this orbit.
        d = bytes((code >> (2 * i)) & 3 for i in reversed(range(11)))
        for order, _ in actions:
            z = 0
            for j in order:
                z = 4 * z + d[j]
            marks[z] = 1
        if (d, N) in keys:
            direct += 1
            used.add((d, N))
            continue
        other += 1
        for family, force in minimal:
            if not family and sum(d) < 4:
                small += 1
                continue
            checks += 1
            b = [x + 4 * (s in family) for x, s in zip(d, MASKS)]
            request = canonical(b, force)
            if request in keys:
                used.add(request)
                continue
            require(request in pairs, 'missing key', request)
            gaps.add(request)
            # If the target contains any other mask, choose one such mask.
            # Its residue is zero. A round of this mask must be available.
            for j, value in enumerate(b):
                if not value:
                    w = b.copy()
                    w[j] = 4
                    repair = canonical(w, N)
                    require(repair in keys, 'missing repair', repair)
                    used.add(repair)
                    repairs += 1
    require(all(marks) and used == keys and gaps == set(pairs), 'coverage')
    return dict(labelled_residues=len(marks), orbits=direct + other, direct=direct,
                other=other, elementary=small, families=len(minimal),
                requests=checks, pair_keys=len(gaps), third_mask_checks=repairs)

def verify(path):
    raw = path.read_bytes()
    keys = set()
    largest = 0
    for record in raw.decode('ascii').splitlines():
        force, *words = record.split()
        entry = check(words, int(force))
        require(entry not in keys, 'duplicate key', entry)
        keys.add(entry)
        largest = max(largest, sum(entry[0]))
    for entry, (i, left, right) in pairs.items():
        for side, text in enumerate((left, right)):
            require(check(text.split(), entry[1], i, side) == entry, 'template')
    return dict(sha256=hashlib.sha256(raw).hexdigest(), universal_keys=len(keys),
                largest_base=largest, **cover(keys))

if __name__ == '__main__':
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name('universal.txt')
    print(json.dumps(verify(path), indent=2))

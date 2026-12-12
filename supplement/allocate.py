"""Four-agent EFX. The certificate lookup is independent of the search program.

allocate(cost) accepts four rows of integers or fractions; outputs lists of
zero-based item labels. For a reduced instance use core(masks, at_most_half)
where at_most_half(i) answers whether agent i's low price is <= half its high
price. It is called at most once. Agent labels start at zero throughout.
"""
from fractions import Fraction
from functools import lru_cache
from itertools import permutations
from pathlib import Path

AGENTS = range(4)
ALPHABET = (0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 12)
DIGITS = '012345689ac'
ORDERINGS = list(permutations(AGENTS))
ACTIONS = [(p, tuple(sum(1 << p[i] for i in AGENTS if s & (1 << i))
                     for s in range(16))) for p in ORDERINGS]

@lru_cache(maxsize=1)
def table():
    records = {}
    with Path(__file__).with_name('universal.txt').open('rb') as stream:
        for line in stream:
            f, *words = line.split()
            items = b''.join(words)
            key = bytes(items.count(c) for c in DIGITS.encode()), int(f)
            records[key] = tuple(w.decode() for w in words)
    return records

def orient(counts, force):
    # p sends canonical labels to actual labels. image acts on sets.
    return min(((bytes(counts[image[j]] for j in ALPHABET), image.index(force)),
                p, image) for p, image in ACTIONS)

def union(masks):
    value = 0
    for s in masks:
        value |= s
    return value

def core(masks, at_most_half):
    """Use only the cheap sets and possibly one binary answer."""
    pools = [[] for _ in range(16)]
    for e, s in enumerate(masks):
        if s not in ALPHABET:
            raise ValueError('core requires masks of size at most two')
        pools[s].append(e)
    counts = [len(p) for p in pools]
    base = [c % 4 for c in counts]
    active = [s for s in ALPHABET if s and counts[s] >= 4]
    if not active and sum(base) < 4:
        # Mask 0 first, hence entire mask-0 rounds followed by singletons.
        items = [e for s in ALPHABET for e in pools[s]]
        return [items[i::4] for i in AGENTS]
    key, p, image = orient(base, 15)
    if key not in table():
        force = union(active)
        for s in active[:]:
            if union(t for t in active if t != s) == force:
                active.remove(s)
        for s in active:
            base[s] += 4
        key, p, image = orient(base, force)
    if key not in table():
        # A third mask, including the empty set, must have a full round.
        extra = next((s for s in ALPHABET if not base[s] and counts[s]), None)
        if extra is not None:
            base[extra] += 4
            key, p, image = orient(base, 15)
    words = table().get(key)
    if words is None:
        text = ''.join(c * k for c, k in zip(DIGITS, key[0]))
        if (text, key[1]) == ('66699999', 9):
            words = (('99', '66', '6', '999') if at_most_half(p[3])
                     else ('99', '69', '69', '69'))
        elif (text, key[1]) == ('666669999999', 15):
            words = (('99', '6669', '669', '999') if at_most_half(p[1])
                     else ('999', '669', '666', '999'))
        else:
            raise RuntimeError('missing certificate', key)
    piles = [[] for _ in AGENTS]
    for i, word in enumerate(words):
        piles[p[i]] = [pools[image[int(c, 16)]].pop() for c in word]
    for s, pool in enumerate(pools):
        if len(pool) % 4 or (pool and s & ~image[key[1]]):
            raise RuntimeError('invalid lift')
        for i in AGENTS:
            piles[i].extend(pool[i::4])
    return piles

def insert(cost, piles, items):
    # Piles are unlabelled here. Existence of a matching is the invariant.
    # Maintain costs and minimum item prices without copying the piles.
    loads = [[sum(row[e] for e in w) for w in piles] for row in cost]
    low = [[min((row[e] for e in w), default=None) for w in piles] for row in cost]
    matching = tuple(AGENTS)
    for e in items:
        for j in AGENTS:
            allowed = []
            for i, row in enumerate(cost):
                v = loads[i][:]
                v[j] += row[e]
                least = min(v)
                k = low[i][:]
                k[j] = row[e] if k[j] is None else min(k[j], row[e])
                allowed.append([k[t] is None or v[t] - k[t] <= least for t in AGENTS])
            matching = next((p for p in ORDERINGS if all(allowed[i][p[i]] for i in AGENTS)), None)
            if matching is not None:
                break
        else:
            raise RuntimeError('no EFX matching')
        piles[j].append(e)
        for i, row in enumerate(cost):
            loads[i][j] += row[e]
            low[i][j] = row[e] if low[i][j] is None else min(low[i][j], row[e])
    return [piles[j] for j in matching]

def allocate(cost):
    """Input has four rows, equal length, at most two nonnegative levels each."""
    if len(cost) != 4 or any(len(row) != len(cost[0]) for row in cost):
        raise ValueError('four equal-length rows required')
    cost = [list(map(Fraction, row)) for row in cost]
    masks = [0] * len(cost[0])
    levels = []
    for i, row in enumerate(cost):
        values = sorted(set(row))
        if len(values) > 2 or (values and values[0] < 0):
            raise ValueError('nonnegative bi-valued rows required')
        # Treat constant rows as all high. A zero row accepts every pile.
        levels.append(values if len(values) == 2 else (1, 1))
        if len(values) == 2:
            for e, c in enumerate(row):
                if c == values[0]:
                    masks[e] |= 1 << i
    kept = [e for e, s in enumerate(masks) if s in ALPHABET]
    removed = [e for e, s in enumerate(masks) if s not in ALPHABET]
    def answer(i):
        lo, hi = levels[i]
        return 2 * lo <= hi
    bags = core([masks[e] for e in kept], answer)
    piles = [[kept[e] for e in bag] for bag in bags]
    return insert(cost, piles, removed) if removed else piles

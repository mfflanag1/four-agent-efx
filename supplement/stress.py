"""Black-box tests for the public four-agent allocator and its reduced core.

Run python3 -B stress.py beside allocate.py and universal.txt. This harness never
imports the search, proof checker or any private allocator utility.
"""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import combinations, combinations_with_replacement, permutations, product
from pathlib import Path
from random import Random
import json

from allocate import allocate, core

ROOT = Path(__file__).resolve().parent
SEED = 20261212
rng = Random(SEED)
REDUCED = tuple(j for j in range(16) if j.bit_count() <= 2)
DELETED = tuple(j for j in range(16) if j not in REDUCED)
N = 10**60
AROUND = ((N - 1, 2 * N), (1, 2), (N + 1, 2 * N))
PRICES = ((0, 1), (1, N), (1, 3), *AROUND, (2, 3), (N - 1, N), (1, 1), (0, 0))
stats = Counter()
core_sets = Counter()
full_sets = Counter()
queries = Counter()


def need(ok, *why):
    if not ok:
        raise ValueError(why)


def partition(piles, m):
    need(len(piles) == 4, "agent count", piles)
    flat = [e for pile in piles for e in pile]
    need(all(type(e) is int for e in flat) and sorted(flat) == list(range(m)),
         "missing, extra or duplicated labels", flat[:40], m)


def exceptional(masks):
    counts = Counter(masks)
    if len(counts) != 2:
        return False
    x, y = counts
    return (x.bit_count() == y.bit_count() == 2 and x ^ y == 15
            and min(counts.values()) >= 3 and counts[x] % 2 == counts[y] % 2 == 1
            and len(masks) % 4 == 0)


def region(masks, piles, queried, low):
    """Check the complete claimed parameter region of one actual output.

    For each deletion and rival, d0 and d1 are the envy differences at the
    normalized prices zero and one. Their sum is twice the difference at 1/2.
    A tight cut must be witnessed in the row the allocator actually queried.
    """
    partition(piles, len(masks))
    tight = False
    for i, own in enumerate(piles):
        expensive = [sum(not (masks[e] & (1 << i)) for e in pile) for pile in piles]
        for e in own:
            a = expensive[i] - int(not (masks[e] & (1 << i)))
            b = len(own) - 1
            for j, pile in enumerate(piles):
                d0, d1 = a - expensive[j], b - len(pile)
                if i == queried:
                    accepted, other = (d0, d1) if low else (d1, d0)
                    need(accepted <= 0 and d0 + d1 <= 0,
                         "half interval", i, j, e, d0, d1, low, Counter(masks))
                    tight |= other > 0 and d0 + d1 == 0
                else:
                    need(d0 <= 0 and d1 <= 0, "unqueried row", i, j, e, d0, d1, Counter(masks))
    need(tight == (queried is not None), "missing tight half cut", queried, low)
    stats["core_comparisons"] += 4 * len(masks)


def reduced(tag, masks):
    need(all(m in REDUCED for m in masks), "bad test construction", masks)
    core_sets[tag] += 1
    asks = exceptional(masks)
    original = tuple(masks)
    outputs = {}
    previous = None
    for answer in ((True, False) if asks else (True,)):
        seen = []

        def callback(i):
            need(asks and not seen and type(i) is int and 0 <= i < 4,
                 "query protocol", Counter(masks), seen, i)
            seen.append(i)
            return answer

        result = core(masks, callback)
        need(tuple(masks) == original, "mutated labels", tag)
        need(len(seen) == int(asks), "query count", seen, Counter(masks))
        axis = seen[0] if asks else None
        if asks:
            need(previous is None or previous == axis, "inconsistent queried axis", seen, previous)
            previous = axis
            queries[str(axis + 1)] += 1
        region(masks, result, axis, answer)
        outputs[answer] = result
        stats["core_calls"] += 1
    stats["core_exception_inputs" if asks else "core_universal_inputs"] += 1
    return previous, outputs


def literal(cost, piles):
    m = len(cost[0])
    partition(piles, m)
    for i, row in enumerate(cost):
        values = [sum(row[e] for e in pile) for pile in piles]
        for e in piles[i]:
            residual = values[i] - row[e]
            for j in range(4):
                need(residual <= values[j], "EFX violation", i, j, e, residual, values[j])
            stats["zero_deletions"] += int(row[e] == 0)
    stats["literal_comparisons"] += 4 * m


def profile(tag, masks, prices, fractional=False, reference=None):
    # Row-specific scaling changes neither cheap masks nor the EFX inequalities.
    scale = (Fraction(11, 19), Fraction(1, 23), Fraction(17, 29), Fraction(31, 7)) if fractional else (1,)*4
    cost = [[scale[i] * (lo if m & (1 << i) else hi) for m in masks]
            for i, (lo, hi) in enumerate(prices)]
    original = [row[:] for row in cost]
    result = allocate(cost)
    need(cost == original, "mutated input", tag)
    literal(original, result)
    if reference is not None:
        axis, outputs = reference
        lo, hi = prices[axis]
        expected = outputs[2 * lo <= hi]
        need(all(set(x) == set(y) for x, y in zip(expected, result)),
             "half-price decision mismatch", axis, lo, hi, Counter(masks))
        stats["public_half_decisions"] += 1
        stats["public_exact_half"] += int(2 * lo == hi)
    encoded = [0] * len(masks)
    for i, row in enumerate(cost):
        levels = sorted(set(row))
        if len(levels) == 2:
            for e, val in enumerate(row):
                if val == levels[0]:
                    encoded[e] |= 1 << i
    removed = sum(e in DELETED for e in encoded)
    stats["inserted_items"] += removed
    stats["instances_with_insertions"] += int(removed > 0)
    stats["instances_with_zero"] += int(any(0 in row for row in cost))
    stats["fractional_instances"] += int(fractional)
    stats["max_items"] = max(stats["max_items"], len(masks))
    full_sets[tag] += 1


def random_prices(pool=PRICES):
    return tuple(rng.choice(pool) for _ in range(4))


def check_controls():
    # A zero-removal violation with every positive-removal comparison satisfied.
    invalid = [[0, 1], [2], [3], [4]]
    for bad, marker in ((invalid, "EFX violation"), ([[0], [0], [2], [3]], "duplicated labels")):
        try:
            literal([[0, 1, 0, 0, 0]] + [[0]*5 for _ in range(3)], bad)
        except ValueError as error:
            need(marker in str(error), "wrong control rejection", error)
        else:
            raise AssertionError("bad output accepted")
    stats["negative_controls"] = 2


def run():
    check_controls()
    for m in range(4):
        for x in combinations_with_replacement(REDUCED, m):
            reduced("small", list(x))
            reduced("small_plus_all_high_rounds", [0] * 12 + list(x))
    for u, v in combinations(REDUCED, 2):
        for a, b in product((1, 2, 3, 4, 5, 8, 13), repeat=2):
            items = [u]*a + [v]*b
            rng.shuffle(items)
            reduced("two_mask_controls", items)
    for u, v in ((3, 12), (5, 10), (6, 9)):
        for a, b in product(range(1, 22), repeat=2):
            items = [u]*a + [v]*b
            rng.shuffle(items)
            ref = reduced("complement_counts", items)
            if exceptional(items):
                for p in ((0, 1), *AROUND, (N-1, N)):
                    prices = list(random_prices(PRICES[:8]))
                    prices[ref[0]] = p
                    profile("complement_threshold", items, prices, reference=ref)
        for a, b in [(3, 5), (5, 7), (7, 5), (9, 3), (3, 101), (101, 3), (155, 157)]:
            items = [u]*a + [v]*b
            rng.shuffle(items)
            ref = reduced("long_complement", items)
            for p in product(AROUND, repeat=4):
                profile("threshold_tensor", items, p, fractional=(a+b <= 12), reference=ref)
            for w in REDUCED:
                reduced("one_item_added", items+[w])
                reduced("one_round_added", items+4*[w])
                reduced("one_item_replaced", items[:-1]+[w])
    # A small inventory and a lifted inventory for each selected support.
    for _ in range(2200):
        support = rng.sample(REDUCED, rng.randint(1, len(REDUCED)))
        items = [m for m in support for _ in range(rng.randrange(4))]
        reduced("sparse_residual", items)
        lifted = items + [m for m in support for _ in range(4*rng.randint(1, 8))]
        rng.shuffle(lifted)
        reduced("overlapping_rounds", lifted)
    for m in range(9):
        for const in product(((0, 0), (1, 1)), repeat=4):
            profile("empty_or_constant", [0]*m, const)
    for price in product(((0, 1), (1, 2), (2, 3)), repeat=4):
        for mask in DELETED:
            profile("single_insertion_class", [0] + [mask]*17 + [15], price)
        profile("all_masks", list(range(16))*3, price)
    for _ in range(1800):
        items = [rng.randrange(16) for _ in range(rng.randrange(151))]
        profile("arbitrary", items, random_prices(), fractional=(rng.randrange(10)==0))
    for _ in range(600):
        items = [rng.choice(DELETED) for _ in range(rng.randint(1, 80))]
        items += [0, 15] + [rng.choice(REDUCED) for _ in range(rng.randint(0, 16))]
        rng.shuffle(items)
        profile("insertion_heavy", items, random_prices(PRICES[:8]))
    for items in ([6]*5003+[9]*5005, [3]*3001+[12]*3007+[5],
                  [0]*4000+[1]*404+[2]*604+[4]*804+[8]*1204):
        reduced("large_lift", items)
        profile("large_lift", items, random_prices(PRICES[:8]))
    for items in ([0]+list(DELETED)*301, [0]+[15]*1000+[7]*999):
        profile("long_reinsertions", items, random_prices(PRICES[:8]))
    # Exercise the interaction between an exceptional core and restoration.
    # Every row has both prices before deletion. Each of the five insertable
    # classes occurs once, in each of the 120 possible relative orders.
    for u, v in ((3, 12), (5, 10), (6, 9)):
        for a, b in ((3, 5), (5, 7)):
            for rank, tail in enumerate(permutations(DELETED)):
                items = [u]*a + [v]*b
                rng.shuffle(items)
                for w, j in zip(tail, sorted(rng.sample(range(a+b+5), 5))):
                    items.insert(j, w)
                prices = ((0, 1), *AROUND)
                k = rank % 4
                profile("exception_with_restoration", items, prices[k:]+prices[:k])
    for name in ["allocate.py", "universal.txt"]:
        need(file_hash(name) == hashes[name], "implementation changed during test", name)
    print(json.dumps(dict(sha256=hashes, seed=SEED, core_inputs_by_family=core_sets,
                          public_inputs_by_family=full_sets, core_inputs=sum(core_sets.values()),
                          public_inputs=sum(full_sets.values()), callback_indices_one_based=queries,
                          checks=stats), indent=2, sort_keys=True))


def file_hash(name):
    return sha256((ROOT/name).read_bytes()).hexdigest()


if __name__ == "__main__":
    hashes = {name:file_hash(name) for name in ("allocate.py", "universal.txt")}
    run()

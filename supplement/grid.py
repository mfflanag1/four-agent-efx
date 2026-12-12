"""Check universal allocations on the full labelled four-agent inventory grid.

Run python3 -B grid.py [universal.txt]. Only the allocation table is input.
For row i, low x_i is in [0,1], and the high price is 1. All arithmetic is exact.
"""
import hashlib
import json
import sys
from collections import Counter
from functools import lru_cache
from itertools import permutations, product
from pathlib import Path

DIGITS = "012345689ac"
MASKS = tuple(int(d, 16) for d in DIGITS)
BITS = (1, 2, 4, 8)
RESIDUES = 4 ** len(MASKS)
MIXED = 3 ** (len(MASKS) - 1)
LEVELS = 2 * MIXED


def require(ok, *why):
    if not ok:
        raise ValueError(why)


def check_piles(words, force, location, ends=((0, 2),) * 4):
    """Prices are doubled. Check each individual removal at both row endpoints."""
    piles = [tuple(int(d, 16) for d in word) for word in words]
    for i, bit in enumerate(BITS):
        for x in ends[i]:
            prices = tuple(x if mask & bit else 2 for mask in range(16))
            cost = [sum(prices[m] for m in pile) for pile in piles]
            for j, rival in enumerate(cost):
                for mask in piles[i]:
                    require(cost[i] - prices[mask] <= rival,
                            "deletion", location, i, j, x, mask)
                if force & bit:
                    require(cost[i] - x <= rival, "force", location, i, j, x)


def read_table(data):
    keys = set()
    literal = extra = largest = 0
    rows = data.decode("ascii").splitlines()
    for number, row in enumerate(rows, 1):
        fields = row.split()
        require(len(fields) == 5 and fields[0].isdigit(), "record syntax", number)
        force, words = int(fields[0]), fields[1:]
        items = "".join(words)
        require(0 <= force <= 15 and all(z in DIGITS for z in items), "alphabet", number)
        counts = tuple(items.count(d) for d in DIGITS)
        require(max(counts) < 8, "base range", number, counts)
        largest = max(largest, max(counts))
        check_piles(words, force, number)
        keys.add((counts, force))
        literal += 8 * len(items)
        extra += 8 * sum(bool(force & bit) for bit in BITS)
    return keys, {
        "sha256": hashlib.sha256(data).hexdigest(),
        "records": len(rows),
        "distinct_keys": len(keys),
        "largest_base_multiplicity": largest,
        "individual_deletion_endpoint_comparisons": literal,
        "additional_force_endpoint_comparisons": extra,
    }


def parity_family():
    """Exactly two complementary two-bit masks. Counts 3+4u, 5+4v."""
    gaps = Counter()
    for mask in MASKS:
        other = 15 ^ mask
        if other not in MASKS:
            continue
        i, j = MASKS.index(mask), MASKS.index(other)
        # The first count is 3 mod 4, the other is 1 mod 4 and at least 5.
        cell = 3 * 4 ** i + 4 ** j
        for first, second in product((0, 1, 2), (1, 2)):
            bit = first * 3 ** (i - 1) + second * 3 ** (j - 1)
            gaps[cell] |= 1 << bit
    require(len(gaps) == 6 and all(bin(v).count("1") == 6 for v in gaps.values()),
            "expected parity classes")
    return gaps


def grid(keys):
    # State number = min(q0,1)*MIXED + sum(min(q[k],2)*3**(k-1)).
    # Here k>0 is an index in MASKS, q[k] is the number of complete rounds.
    full = (1 << LEVELS) - 1
    positive_zero_mask = ((1 << MIXED) - 1) << MIXED
    bitsets = []
    for k in range(10):
        length = 3 ** k
        pattern = "0" * (2 * length) + "1" * length
        z = int(pattern * (LEVELS // (3 * length)), 2)
        bitsets.append((z, z << length, z << (2 * length)))

    @lru_cache(maxsize=None)
    def targets(start, force):
        # Mask 0 always extends. Its base can itself contain one full round.
        ok = positive_zero_mask if start[0] else full
        for mask, e, bits in zip(MASKS[1:], start[1:], bitsets):
            # A marked nonempty mask permits arbitrary additional rounds.
            # Otherwise only the exact base quotient (0 or 1) is admissible.
            if mask & force == mask:
                if e:
                    ok &= bits[1] | bits[2]
            else:
                ok &= bits[e]
        return ok

    actions = []
    for pi in permutations(BITS):
        image = tuple(sum(pi[i] for i, bit in enumerate(BITS) if m & bit)
                      for m in range(16))
        require(all(bool(m & bit) == bool(image[m] & pi[i])
                    for m in range(16) for i, bit in enumerate(BITS)), "incidence")
        to_index = tuple(MASKS.index(image[m]) for m in MASKS)
        powers = tuple(4 ** j for j in to_index)
        inverse = tuple(to_index.index(j) for j in range(len(MASKS)))
        actions.append((image, powers, inverse))
    require(len(actions) == 24, "permutations")

    universal = bytearray(RESIDUES)
    covered = Counter()
    for counts, force in keys:
        solid = force == 15 and max(counts) < 4
        residue = tuple(z % 4 for z in counts)
        for image, powers, inverse in actions:
            cell = sum(z * p for z, p in zip(residue, powers))
            if solid:
                universal[cell] = 1
            else:
                start = tuple(counts[j] // 4 for j in inverse)
                covered[cell] |= targets(start, image[force])

    gaps = parity_family()
    small = missing = 0
    for cell, ready in enumerate(universal):
        if ready:
            require(cell not in gaps, "universal parity witness", cell)
            continue
        z = cell
        residue = []
        for _ in MASKS:
            residue.append(z % 4)
            z //= 4
        # With no nonempty-mask round and <4 residual chores, mask-0
        # rounds may still be absent or present in arbitrary numbers.
        trivial = 0
        if sum(residue) < 4:
            trivial = 1 | (1 << MIXED)
            small += 2
        absent = full ^ (covered[cell] | trivial)
        require(absent == gaps[cell], "unexpected uncovered set", residue,
                "extra", bin(absent & ~gaps[cell]).count("1"),
                "omitted", bin(gaps[cell] & ~absent).count("1"))
        missing += bin(absent).count("1")
    return {
        "permutations": len(actions),
        "labelled_residues": RESIDUES,
        "universal_bare_residues": sum(universal),
        "remaining_residues": RESIDUES - sum(universal),
        "small_classes_used": small,
        "quotient_classes_per_residue": LEVELS,
        "labelled_classes": LEVELS * RESIDUES,
        "classes_with_universal_allocation": LEVELS * RESIDUES - missing,
        "universal_exceptions": missing,
        "universal_exceptions_exactly_parity_family": True,
    }


def one_comparison():
    # Each representative has a single threshold row. The remaining
    # coordinates have their entire [0,1] intervals on both sides.
    templates = [
        (3, 5, 9, 4, ("99", "66", "6", "999"), ("99", "69", "69", "69")),
        (5, 7, 15, 2, ("99", "6669", "669", "999"), ("999", "669", "666", "999")),
    ]
    result = []
    for six, nine, force, agent, low, high in templates:
        for words, interval in ((low, (0, 1)), (high, (1, 2))):
            require(Counter("".join(words)) == Counter({"6": six, "9": nine}),
                    "template counts", words)
            ends = [(0, 2)] * 4
            ends[agent - 1] = interval
            check_piles(words, force, "template", ends)
        result.append({"counts_6_9": [six, nine], "force_decimal": force,
                       "agent_1_based": agent, "at_most_half": low, "at_least_half": high})
    # The 3,5 template extends in mask 9; the 5,7 template extends in
    # both masks, after exchanging the two complementary masks.
    require(templates[0][:3] == (3, 5, 9) and templates[1][:3] == (5, 7, 15),
            "template lift")
    return result


def main(path):
    keys, report = read_table(path.read_bytes())
    report["grid"] = grid(keys)
    report["one_comparison_templates"] = one_comparison()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("Usage: python3 -B grid.py [path/to/universal.txt]")
    main(Path(sys.argv[1]) if len(sys.argv) == 2 else Path(__file__).with_name("universal.txt"))

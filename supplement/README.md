# Verification supplement

**EFX for four agents with personalized bi-valued chore costs**

This folder contains everything needed to verify the finite lemma and reproduce the allocation table. No network, external data, optimizer, or Python packages are required. Use Python 3.11 or later with assertions enabled. The recorded environment was Python 3.15.0, Apple Clang 17, macOS.

## Quick proof check

Run from this folder.

```sh
python3 -B verify.py
python3 -B grid.py
```

The first command verifies every witness and the reduction in Lemma 6. It reads only `universal.txt`. The second checks the same table independently, including each removal against every rival. It uses a labelled grid of quotient classes instead of the lemma's minimal families. Both also check the four allocations printed in Table 1. Expected outputs are [verified.json](verified.json) and [grid.json](grid.json).

The table has SHA-256 `db608688b695d9728e62593005afbc52257b0982dfa61adfc4051775a91e1e77`. Its 198,297 entries are universal allocations. The four conditional templates are stated separately in the paper and coded in each checker. The earlier exploratory certificate is unnecessary.

## Complete replay

```sh
python3 -B replay.py --regenerate
```

This checks the table digest, runs the two verifiers, exercises the allocator and runs negative controls. It compiles `search.cpp` in a temporary subdirectory with a C++17 compiler and compares the regenerated table and search log byte for byte. The default compiler is `c++`. Set CXX to another compiler executable if needed. Use `--jobs 1` to reduce peak memory. Omit `--regenerate` to run all Python checks without a compiler. A successful run ends in PASS.

| File | Role |
|---|---|
| [verify.py](verify.py) | The proof check described in Section 5. It accepts an optional file path. |
| [grid.py](grid.py) | Independent check of 495,338,913,792 labelled classes including infinite tails. Exactly 36 classes require the templates. |
| [search.cpp](search.cpp) | Deterministic enumeration of protected allocations. It takes no input. Standard output is the table, standard error contains [counts](search.log). |
| [allocate.py](allocate.py) | Allocation for four labelled rows, plus an interface using at most one comparison on a reduced instance. |
| [stress.py](stress.py) | Black-box checks of labels, every possible removal, both responses to the comparison, and restoration. See [stress.json](stress.json). |
| [controls.py](controls.py) | Rejection of false protection, wrong interval assignments and a deleted third-set repair. See [controls.json](controls.json). |

## Using the algorithm

```python
from allocate import allocate, core

# Each row uses its own pair. A zero level is permitted.
costs = [[0, 2, 0, 2, 2, 0],
         [4, 1, 1, 4, 4, 4],
         [2, 9, 2, 2, 9, 2],
         [7, 7, 7, 7, 7, 7]]
print(allocate(costs))

# Three items cheap for agents 2,3 and five cheap for agents 1,4.
# Owner and item indices in the code start at zero.
masks = [6] * 3 + [9] * 5
print(core(masks, lambda i: True))
print(core(masks, lambda i: False))
```

Pass integers or Fraction values. Each output is a list of four lists of zero-based item labels in input owner order. The callback in `core` answers whether twice owner i's low cost is at most the high cost. It is used exactly once on the exceptional family and never otherwise. The full `allocate` function uses cost information for restorations. It caches the fixed table after first use.

## What one line certifies

Each line begins with the decimal encoding of a protected set F. Four nonempty words follow, in owner order. Each hexadecimal digit is one chore. Bit values 1, 2, 4 and 8 mark the cheap agents. The count of each digit across all four words gives the inventory.

For instance, `15 990 600 609 996` contains three 6s, five 9s and four 0s. It is exactly the first repair described in Section 5.1. Each observer has four pile costs, affine in that observer's own low price. At low price zero the protected owners must be envy-free. At price one the bundle sizes must differ by at most one. At other prices each fixed comparison follows by linearity. Lemma 4 justifies additional rounds. In particular an absent mask with a positive target count needs careful treatment. The 36 exceptions in the grid are precisely the classes proved separately in Proposition 3 and Table 1.

The proof combines an unbounded mathematical reduction with an exhaustive finite check. The stress tests are separate implementation evidence. No failure of a witness search is used as proof of impossibility.

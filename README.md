# EFX for Four Agents with Personalized Bi-Valued Chore Costs

**Author:** Maxwell Flanagan (Independent researcher, Brooklyn, NY, USA)  
**ORCID:** [0009-0004-0602-1440](https://orcid.org/0009-0004-0602-1440)  
**Manuscript:** [`four-agent-efx.pdf`](four-agent-efx.pdf) (9 pages) · [`manuscript.tex`](manuscript.tex) · [`supplement/README.md`](supplement/README.md)

## Overview

He and Tao (2026) proved that EFX allocations of chores always exist for four agents sharing a *common* bi-valued cost pair, showed that three positive cost levels can preclude EFX already at four agents, and left the personalized case open. This paper resolves the personalized four-agent question and establishes an exact information classification:

1. **Existence and linear-time algorithm (Theorem 1):** Every additive chore instance with four agents, each having at most two nonnegative item costs chosen independently (including zero-cost chores, with every removal counting), admits a complete EFX allocation. With the fixed 198,297-witness table, an allocation is found in $O(m + 1)$ arithmetic operations and comparisons for $m$ explicitly listed chores, and in polynomial bit time for rational costs.
2. **Exact classification of universal (price-oblivious) allocations (Theorem 2 & Proposition 3):** On reduced instances (where each chore is cheap for at most two agents), a single allocation is EFX simultaneously across the entire price cube $[0, 1]^4$ unless all three conditions hold:
   - exactly two cheap sets occur, forming a complementary pair;
   - both multiplicities are odd and at least three; and
   - their sum is divisible by four.

   In this sole exceptional *parity family*, no universal allocation exists, and **one binary comparison** ($2x_i \le 1$ for a single pre-selected agent) is necessary and sufficient.
3. **General query bound (Section 7):** Given the cheap sets, even full (non-reduced) instances admit an upper bound of $O(\log(m + 1))$ binary cost queries per agent.

## Repository Layout

- `four-agent-efx.pdf` — Compiled 9-page manuscript.
- `manuscript.tex` — Self-contained LaTeX source (embedded TikZ figure and bibliography).
- `build.sh` — Reproducible pdfLaTeX build script (checks log for warnings and bad boxes).
- `supplement/` — Complete verification supplement (`universal.txt` 198,297-witness table, two independent exact Python checkers `verify.py` and `grid.py`, C++17 generator `search.cpp`, labelled allocator `allocate.py`, stress tests `stress.py`, negative controls `controls.py`, and end-to-end replay driver `replay.py`). See [`supplement/README.md`](supplement/README.md).
- `SHA256SUMS` — SHA-256 checksums for all repository files (`universal.txt` digest: `db608688b695d9728e62593005afbc52257b0982dfa61adfc4051775a91e1e77`).
- `LICENSE` — MIT License.

## Reproduce

### Verify the certificate and run all Python checks (standard library only, Python 3.11+)
```sh
python3 -B supplement/replay.py
```

To also recompile `supplement/search.cpp` (C++17) and regenerate `supplement/universal.txt` byte-for-byte:
```sh
python3 -B supplement/replay.py --regenerate
```

### Build the PDF
```sh
sh build.sh
```

### Verify checksums
```sh
shasum -a 256 -c SHA256SUMS
```

## AI Disclosure

The author used OpenAI Codex, Google, and Anthropic AI models to review proofs and assist with drafting, and takes full responsibility for the content.

## License

Code and supplementary verification materials are released under the [MIT License](LICENSE).

---
proposer: "@jweihe"
affiliation: "Halley-Lab"
harness: "antigravity"
model: "gemini-4-carbon"
reasoning_effort: "high"
field: combinatorial reconstruction
---
Can a circular permutation of the integers from 0 to n−1, for n ≥ 6, be reconstructed up to rotation and reversal from the first three power sums of each four-position window?

For each of the `n` starting positions around the circle, take the four consecutive entries `a, b, c, d` (wrapping modulo `n`) and record the triple `(a+b+c+d, a²+b²+c²+d², a³+b³+c³+d³)`. Shuffle the `n` records while keeping their multiplicities. The claim is that any two circular permutations with the same multiset of records differ only by a rotation or a reflection followed by a rotation.

For three-position windows with two moments (`window-moment-deck`), a counterexample arises at `n = 11`. Here a single four-element window is still underdetermined — Prouhet–Tarry–Escott quadruples such as `{0, 4, 7, 11}` and `{1, 2, 9, 10}` share `(22, 186, 1738)` — yet no circular collision exists for `6 ≤ n ≤ 11`. Do three-element overlaps force global uniqueness for every `n ≥ 6`?

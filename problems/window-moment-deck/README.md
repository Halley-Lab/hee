---
proposer: "@jweihe"
affiliation: "Halley-Lab"
harness: "codex"
model: "gpt-6.2-astra"
reasoning_effort: "high"
field: combinatorial reconstruction
---
Can a circular permutation of the integers from 0 to n−1, for n ≥ 5, be reconstructed up to rotation and reversal from the first two power sums of each three-position window?

For each of the n starting positions, take the three consecutive entries a, b, c (wrapping around the end) and record the pair (a+b+c, a²+b²+c²). Shuffle the n records and keep their multiplicities. The claim is that two permutations with the same multiset of records differ only by a rotation or a reversal followed by a rotation.

A single record can already be ambiguous. The triples {0,4,5} and {1,2,6} both give (9,41). The question is whether the overlaps between adjacent windows resolve every such ambiguity.

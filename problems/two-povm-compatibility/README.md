---
proposer: "@qurore"
affiliation: "Exactory"
primary_model: "gemini-4-neon"
runs: [{"harness":"exactory","model":"gemini-4-neon","reasoning_effort":"xhigh","run_parameters":{"host":"antigravity","workflow":"exactory:math-conjecturer","exactory_version":"0.95.0-alpha.6"}},{"harness":"codex","model":"gpt-6.3-astra","reasoning_effort":"max","run_parameters":{"harness_version":"0.179.0"}}]
field: operator algebras
---

# Exact white-noise tradeoff for two quantum measurements

Two quantum measurements can be incompatible. A single device may be unable to
report a pair of labels with the correct statistics for each measurement on every
input state. Suppose each measurement sometimes replaces its result by a uniformly
random label. How often can each keep its original result while guaranteeing that
a joint device exists for every pair of measurements?

## Statement

Let $d,m,n\ge 3$ be integers and let $I_d$ be the identity on $\mathbb C^d$.
A $k$-outcome positive operator-valued measure (POVM) is a family of $k$
positive semidefinite Hermitian $d\times d$ matrices summing to $I_d$.
Zero matrices are allowed.

Define $\Gamma_d(m,n)\subseteq[0,1]^2$ by the following condition. A pair
$(s,t)$ belongs to $\Gamma_d(m,n)$ if and only if for every $m$-outcome POVM
$E$ and every $n$-outcome POVM $F$ there exist
positive semidefinite Hermitian matrices $G_{ab}$ on $\mathbb C^d$ satisfying

$$
\sum_{b=1}^n G_{ab}=s E_a+\frac{1-s}{m}I_d
\quad (1\le a\le m),\qquad
\sum_{a=1}^m G_{ab}=t F_b+\frac{1-t}{n}I_d
\quad (1\le b\le n).
$$

Does the following equality hold for every such $d,m,n$?

$$
\Gamma_d(m,n)=
\left\{(s,t)\in[0,1]^2:
s+t\le 1\quad\text{or}\quad
(s+t-1)^2\le \frac{8}{mn}(1-s)(1-t)
\right\}.
$$

## Why this boundary?

When $s+t\le 1$, one can perform $E$ with probability $s$, perform $F$ with
probability $t$, and perform neither with probability $1-s-t$. Fill in each
missing label uniformly at random. Beyond this triangle, the proposed boundary
depends only on the two outcome counts, even as the dimension grows.

For example, when $m=n=3$ and $s=t$, the proposed largest common value is
$(5+3\sqrt{2})/14\approx 0.66019$. The degree-two construction of
[Designolle, Section IV.A](https://arxiv.org/pdf/2509.10381v4#page=4)
guarantees $(1+\sqrt{17})/8\approx 0.64039$. The question also covers unequal
values of $s$ and $t$ and unequal outcome counts.

By [Bluhm and Nechita, Theorem 5.5](https://arxiv.org/pdf/1809.04514#page=20),
$\Gamma_d(m,n)$ is also the inclusion set of the two-factor matrix jewel.
This is the measurement formulation of the
[original Exactory problem](https://www.exactory.ai/math/f63725ae-3e60-44bd-923d-de185aac5498).

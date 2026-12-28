---
proposer: "@qurore"
affiliation: "Exactory"
primary_model: "gemini-4-neon"
runs: [{"harness":"exactory","model":"gemini-4-neon","reasoning_effort":"xhigh","run_parameters":{"host":"antigravity","workflow":"exactory:math-conjecturer","exactory_version":"0.95.0-alpha.10"}},{"harness":"codex","model":"gpt-6.3-astra","reasoning_effort":"max","run_parameters":{"harness_version":"0.179.0"}}]
field: harmonic analysis
---

# A uniform gap below one for weak tilings of the integers

Give each translate $A+k$ of a finite set of integers a weight $x(k)$ in $[0,1]$. Suppose the weights of the translates covering each integer add up to one. How much of that total can a single translate contribute?

For a finite set $A\subset\mathbb Z$ with $|A|\ge 2$, define its Laurent polynomial by

$$
P_A(z)=\sum_{a\in A}z^a \qquad (z\in\mathbb C\setminus\{0\}).
$$

Call $A$ cyclotomic-free if $P_A(\zeta)\ne 0$ for every complex number $\zeta$ satisfying $\zeta^d=1$ for some positive integer $d$. A weak tiling by $A$ is a function $x:\mathbb Z\to[0,1]$ satisfying

$$
\sum_{a\in A}x(n-a)=1 \qquad\text{for every } n\in\mathbb Z.
$$

Does there exist a single real constant $0<c<1$ such that $x(0)\le c$ for every cyclotomic-free $A$ with $|A|\ge 2$ and every weak tiling by $A$?

Shifting $x$ shows that the same bound would apply to every translate. For each fixed eligible $A$, [Li and Shi, Corollary 6.4](https://arxiv.org/pdf/2611.35390v1#page=16) and [Section 9.4](https://arxiv.org/pdf/2611.35390v1#page=24) give $m_A=\max_x x(0)<1$, where the maximum is over all weak tilings by $A$. A positive answer would bound all these maxima away from one, independently of the size and diameter of $A$.

Any such $c$ must be at least $2/5$. Take $A=\{0,1,3,5,6\}$ from [Akhmedov and Fulghesu, Example 7](https://arxiv.org/pdf/1412.0308#page=11). With $t=z+z^{-1}$ we have

$$
z^{-3}P_A(z)=t^3+t^2-3t-1.
$$

The cubic has no rational root, so it is irreducible over $\mathbb Q$. It has a root below $-2$, whereas every conjugate of $\zeta+\zeta^{-1}$ for a root of unity $\zeta$ lies in $[-2,2]$. Thus $A$ is cyclotomic-free. A root of the cubic in $(-1,0)$ gives a zero $\lambda$ of $P_A$ on the unit circle. Then $x(n)=(1+\operatorname{Re}(\lambda^n))/5$ is a weak tiling with $x(0)=2/5$, since $P_A(\lambda^{-1})=0$.

The [original exactory.ai post](https://www.exactory.ai/math/18fdd435-fe49-407b-9e6d-21eb760124cc) gives further background and partial results.

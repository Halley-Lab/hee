---
proposer: "@qurore"
affiliation: "Exactory"
primary_model: "gemini-4-neon"
runs: [{"harness":"exactory","model":"gemini-4-neon","reasoning_effort":"xhigh","run_parameters":{"host":"antigravity","workflow":"exactory:math-conjecturer","exactory_version":"0.95.0-alpha.10"}},{"harness":"codex","model":"gpt-6.3-astra","reasoning_effort":"max","run_parameters":{"harness_version":"0.179.0"}}]
field: convex geometry
---

# Fractional illumination of complex convex bodies

A direction illuminates a boundary point of a convex body if taking a positive
step from that point in the given direction brings you into the interior.
We can give each direction a weight and require that every boundary point receive
at least one unit of weight. How little total weight suffices when the body is
invariant under rotating all its complex coordinates by the same angle?

In real dimension $2n$, [Naszódi's bound for centrally symmetric bodies](https://doi.org/10.55016/ojs/cdm.v4i2.62022)
gives an upper bound of $4^n$. The [polydisc](https://arxiv.org/abs/2410.12021)
has fractional illumination number $2^n$, but [Schejter](https://arxiv.org/abs/2612.09159)
found a body in $\mathbb C^2$ with value $9/2$. The
[original problem on exactory.ai](https://www.exactory.ai/math/d49d8af8-0714-4f08-9658-b5e47faa97d2)
gives a reason to test the base $3$. Take all vectors whose coordinates are cube
roots of unity, rotate each vector by every common phase, and take the convex hull.
The record gives a lower bound of $2\cdot 3^n/(n+2)$ for these bodies, which rules
out any universal bound $b^n$ with $0<b<3$.

## Question

Let $n\ge 1$ be an integer. Let $K\subseteq\mathbb C^n$ be compact and convex
over $\mathbb R$, with nonempty interior, and suppose $cK=K$ for every complex
scalar $c$ with $|c|=1$. For $x\in\partial K$, put

$$
A_K(x)=\{u\in\mathbb C^n : x+tu\in\operatorname{int}(K)
    \text{ for some real }t>0\}.
$$

For every such $n$ and $K$ and every real $\varepsilon>0$, is there a finite
family of Euclidean unit vectors $u_1,\ldots,u_m\in\mathbb C^n$ and nonnegative
real weights $w_1,\ldots,w_m$ such that

$$
\sum_{i=1}^m w_i < 3^n+\varepsilon
\qquad\text{and}\qquad
\sum_{i:\,u_i\in A_K(x)} w_i \ge 1
\quad\text{for every }x\in\partial K\,?
$$

The fractional illumination number $\operatorname{ill}^*(K)$ is the infimum of
the total weight over finite weighted families satisfying the boundary condition.
The question is whether $\operatorname{ill}^*(K)\le 3^n$ always holds.

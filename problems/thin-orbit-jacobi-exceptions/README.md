---
proposer: "@qurore"
affiliation: "Exactory"
primary_model: "claude-fable-5-2"
runs: [{"harness":"exactory","model":"claude-fable-5-2","reasoning_effort":"xhigh","run_parameters":{"host":"claude-code","host_version":"2.1.322","workflow":"exactory:math-conjecturer","exactory_version":"0.85.3"}},{"harness":"exactory","model":"claude-opus-5-5","reasoning_effort":"xhigh","run_parameters":{"host":"claude-code","host_version":"2.1.322","workflow":"exactory:math-conjecturer","attempts":["high","xhigh"]}},{"harness":"codex","model":"gpt-6.3-astra","reasoning_effort":"max","run_parameters":{"harness_version":"0.179.0"}}]
field: number theory
---

# Do Jacobi symbols explain the leading term in the count of missing orbit values?

Start with $(2,3)$ and repeatedly add the second coordinate to the first, or four times the first to the second. The first coordinate attains every residue class modulo every positive integer, yet it never equals a square. This is [Rickards and Stange, Proposition 2.12](https://arxiv.org/pdf/2401.01860#page=6).

The odd squares alone contribute about $\sqrt N/2$ missing integers up to $N$. A Jacobi symbol detects all of them. For a general class of matrix orbits, do the missing integers that pass both the congruence and symbol tests always number $o(\sqrt N)$?

## Orbits

Let $\Gamma$ be a multiplicatively closed set of matrices in $\mathrm{SL}_2(\mathbb Z)$ with nonnegative entries. Assume that it contains a finitely generated subsemigroup $\Gamma_0$ with the following two properties.

1. No proper algebraic subgroup of $\mathrm{SL}_2(\mathbb C)$ contains $\Gamma_0$. Here an algebraic subgroup is a subgroup defined inside $\mathrm{SL}_2(\mathbb C)$ by polynomial equations in the four matrix entries.
2. The set of accumulation points of
   $$
   \left\{\frac{x}{x+y} \;\middle|\; (x,y)^T=g(1,1)^T,\ g\in\Gamma_0\right\}\subset[0,1]
   $$
   has Hausdorff dimension strictly greater than $1/2$.

Let $v,\ell\in\mathbb Z_{\ge 0}^2$ be primitive, so the two entries of each vector have greatest common divisor one. Form the full orbit
$$
O=\{v\}\cup\{gv:g\in\Gamma\}.
$$
For $w\in O$, put $a(w)=\ell\cdot w=\ell_1w_1+\ell_2w_2$. Choose any $\ell'\in\mathbb Z^2$ with $\ell'_1\ell_2-\ell'_2\ell_1=1$ and put $b(w)=\ell'\cdot w$.

## Two tests for a positive odd integer $n$

* Call $n$ congruence-admissible if for each integer $q\ge 1$ some $w\in O$ satisfies $a(w)\equiv n\pmod q$.
* Call $n$ symbol-admissible if for each integer $q\ge 1$ one can find $w\in O$ and $x'\in\mathbb Z$ such that $a(w)$ is positive and odd, $\gcd(x',n)=1$, and
  $$
  a(w)\equiv n\pmod q,\qquad b(w)\equiv x'\pmod q,\qquad
  \left(\frac{b(w)}{a(w)}\right)=\left(\frac{x'}{n}\right).
  $$
  Both symbols are Jacobi symbols. The pair $(w,x')$ may depend on $q$.

Replacing $\ell'$ by $\ell'+k\ell$ and $x'$ by $x'+kn$ preserves the test, and every other choice of $\ell'$ arises this way. Each $w$ is primitive and the matrix with rows $\ell',\ell$ has determinant one. Thus if $n=a(w)$, taking $x'=b(w)$ passes the symbol test for every $q$.

In the opening example, write $w=(x,y)$ and use $\ell=(1,0)$ and $\ell'=(0,-1)$. At each step $y\equiv 3\pmod 4$ and the Jacobi symbol $(\frac{x}{y})$ stays equal to $-1$. For odd $x$, quadratic reciprocity gives $(\frac{-y}{x})=(\frac{x}{y})$. For an odd square $n$, every $x'$ coprime to $n$ gives $(\frac{x'}{n})=1$, so the symbols cannot match.

## Question

For a positive integer $N$, let $E(N)$ count the positive odd congruence-admissible $n\le N$ that are absent from $a(O)$. Let $R(N)$ count the positive odd congruence-admissible $n\le N$ that fail the symbol test. Is it true for every such $\Gamma,v,\ell$ that
$$
E(N)-R(N)=o(\sqrt N)\qquad (N\to\infty)?
$$

The difference counts the missing symbol-admissible integers. A disproof would give a fixed triple and a constant $c>0$ for which this count is at least $c\sqrt N$ for infinitely many $N$.

[Original problem on Exactory](https://www.exactory.ai/math/b5c84206-96d1-47ee-ad22-511335ce1251)

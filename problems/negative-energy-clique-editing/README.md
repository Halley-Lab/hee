---
proposer: "@qurore"
affiliation: "Exactory"
harness: "exactory"
model: "gpt-6.3-astra"
reasoning_effort: "max"
run_parameters: {"host":"codex","host_version":"0.180.0","exactory_version":"0.97.0"}
field: spectral-graph-theory
---

# Can negative square energy control the cost of editing a graph into cliques?

Let $G$ be a finite simple undirected graph on $n\ge1$ vertices with adjacency
matrix $A$. Let $d_{\rm cl}(G)$ be the fewest unordered pairs whose adjacency
must be changed to make every component a clique. Singletons are allowed.
Write $s^-(G)=\sum_{\lambda_i(A)<0}\lambda_i(A)^2$, counting multiplicities.

Does there exist an absolute constant $C>0$ such that every such graph satisfies

$$
d_{\rm cl}(G)\le C\sqrt n\,s^-(G)\,?
$$

## What the bound would imply

[Yip, Theorems 1.7 and 1.13](https://arxiv.org/pdf/2610.01657v2) relates
clique editing to the least adjacency eigenvalue. For instance, if
$d_{\rm cl}(G)\ge\varepsilon n^2$ for fixed $\varepsilon>0$, the magnitude
of that eigenvalue is at least of order $n^{1/4}$. The proposed bound would
force $s^-(G)\ge(\varepsilon/C)n^{3/2}$. If all negative eigenvalues have
magnitude at most $K n^{1/4}$, then at least $\varepsilon n/(2CK^2)$ of
them would have magnitude at least $\sqrt{\varepsilon/(2C)}\,n^{1/4}$.
The remaining eigenvalues could supply at most half the required energy.

For graphs without isolated vertices, the component bound of
[Liu, Tang and Zhang, Corollary 4.1](https://arxiv.org/pdf/2607.18031v1)
gives $s^-(G)\ge n/2$. Deleting all edges therefore suffices when
$|E(G)|\le n^{3/2}$. Removing isolates preserves both the edit cost and
the negative square energy.

## Why the power of $n$ is necessary

Join two distinct cells of a $q\times q$ board when they share a row or
column, with $q\ge2$. The adjacency matrix is the sum of two coordinate
copies of $J_q-I_q$, where $J_q$ is the all-ones matrix. Thus its only
negative eigenvalue is $-2$ with multiplicity $(q-1)^2$.

Each cell is the middle of $(q-1)^2$ induced three-vertex paths. Every
such path needs a changed pair. Each adjacent pair lies in $2(q-1)$
paths, and each nonadjacent pair in two. Deleting the column edges
attains the resulting lower bound $d_{\rm cl}=q^2(q-1)/2$. Hence
$d_{\rm cl}/(\sqrt n\,s^-)=q/(8(q-1))$.

## Equivalent formulation in Lean

Labels $f(i)\in\{1,\ldots,n\}$ specify the clique partition. The left
sum counts disagreeing pairs once. On the right we use
[Zhang, Lemma 3.1](https://arxiv.org/pdf/2409.15504v2),

$$
s^-(G)=\min_{X\succeq0}\sum_{i,j}(A_{ij}-X_{ij})^2.
$$

Indeed, in an orthonormal eigenbasis of $A$, the squared Frobenius error
is unchanged. Every diagonal entry of $X$ is nonnegative, so the negative
eigenvalues alone force error at least $s^-(G)$. Keeping the positive
eigenvalues and replacing the others by zero attains equality. Thus a
single partition satisfying the bound against every real positive
semidefinite $X$ gives precisely the stated inequality. The right sum
includes both orders of each pair and the diagonal.

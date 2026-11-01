# Local refinement: theorem package and quantitative diagnostics

This note reconstructs the supplied notebook [R0] and blueprint §§3.1–3.8
from their local contents. The proofs below are mathematical deductions, while
`tests/test_algebra.py` and `tests/test_rules.py` provide finite float64
consistency checks. No saved notebook output substitutes for a test, and no
new external literature retrieval, priority verification, or practical optimizer
comparison is claimed. Source IDs and inherited access limits refer to
`source_ledger.jsonl`: companion/Newton/Cayley–Hamilton and concomitant
ingredients are classical (background R1–R3); left and right invariant metric
gradients are established ingredients (R4–R5). Their average is not claimed as
a newly invented optimizer. Historical novelty of the precise package remains
unconfirmed.

## Model and sign convention

Fix a dimension n ≥ 2, real square invertible factors A, and arbitrary real
local gradients G. Dimension n=1 is a control. A single shared continuous,
memoryless rule F sees only (A,G) and fixed method configuration. Its gate
velocity is −mF(A,G), with m>0. The direction F itself contains neither a
negative sign nor a mass. Context, other gates, global gradients, depth,
optimizer state and transported metrics lie outside this information model.
For W=BC with output gradient G, the child gradients are GCᵀ and BᵀG.
For every B,C,G and positional allocation 0<t<1 require

    F(BC,G) = t F(B,GCᵀ) C + (1−t) B F(C,BᵀG).             (R)

This is conservation of total learning mass, which experiments fix to one.
Universal descent means ⟨G,F(A,G)⟩_F ≥ 0 for every A,G. The residual in code
is parent minus split positive direction, so the velocity difference has the
opposite sign. Exact compatibility and descent are statements over real
arithmetic; they do not promise small floating point error for ill-conditioned
inputs or strict descent for every gradient.

## Classification with continuous coefficients

Let K(H)=F(I,H) and Ψ(H)=K(H)ᵀ. Varying t in (R) equates each child term to
the parent. Taking the two identity insertions gives

    F(A,G) = A K(AᵀG) = K(GAᵀ) A.                         (1)

Set G=A⁻ᵀH and then S=Aᵀ to obtain

    K(S⁻¹HS) = Sᵀ K(H) S⁻ᵀ,
    Ψ(S⁻¹HS) = S⁻¹ Ψ(H) S.                               (2)

Conversely, (2) and F(A,G)=AK(AᵀG) imply (R). Indeed put H=CᵀBᵀG;
using S=Cᵀ gives K(BᵀGCᵀ)=C K(H) C⁻¹. Hence both
F(B,GCᵀ)C and BF(C,BᵀG) equal BC K(H), the parent.
The local pairing becomes the similarity invariant scalar

    q(H) = ⟨H,K(H)⟩_F = tr(H Ψ(H)).                       (3)

We prove rather than assume that every continuous Ψ in (2) has unique
continuous scalar coefficients depending on the first n power traces.
Write p_k(H)=tr(H^k), p(H)=(p_1,…,p_n).
For any prescribed p∈R^n, form c_0=1 and

    c_k = −(1/k) sum_{i=1}^k c_{k−i} p_i,   1≤k≤n.       (4)

The real companion C(p) has ones on the superdiagonal and final row
(−c_n,−c_{n−1},…,−c_1). Its characteristic polynomial is
x^n+c_1 x^(n−1)+…+c_n. Newton's identities, inductively using (4),
give p_k(C(p))=p_k for every 1≤k≤n. Thus all of R^n is realized;
there is no requirement that eigenvalues be real. For example p=(0,−2)
gives C=[[0,1],[−1,0]]. This also handles n=1 with C(p)=[p_1].

For small nonzero s, I+sH is invertible and commutes with H. Equivariance
in (2) implies Ψ(H)(I+sH)=(I+sH)Ψ(H); subtracting and dividing by s
shows that Ψ(H) commutes with H. On C=C(p), e_1ᵀC^j=e_{j+1}ᵀ
for 0≤j<n. A matrix X commuting with C is determined by its first row:
its ith row is e_1ᵀC^(i−1)X=e_1ᵀXC^(i−1). In particular first row
zero implies X=0. The matrices I,C,…,C^(n−1) have successive coordinate
vectors as their first rows. Therefore

    Ψ(C(p)) = sum_{k=1}^n a_k(p) C(p)^(k−1),
    a_k(p) = Ψ(C(p))_{1k}.                                (5)

Since C(p) is polynomial in p, each a_k is continuous.

If a row vector ℓᵀ is cyclic for H, the matrix S with rows
ℓᵀ,ℓᵀH,…,ℓᵀH^(n−1) is invertible. Cayley–Hamilton gives
SH=C(p(H))S, including the reversed-coefficient final row. Thus H is
similar over the reals to C(p(H)). These cyclic matrices are dense:
for a fixed nonzero ℓ, det[ℓ,Hᵀℓ,…,(Hᵀ)^(n−1)ℓ] is a polynomial
in entries of H and is not identically zero. Extend ℓ to a basis and
choose Hᵀ to send successive basis vectors to their successors to
exhibit a nonzero value. Its nonvanishing set is dense, and every matrix
there has a cyclic row vector.
Similarity transports (5) to these cyclic matrices. Continuity of Ψ, a and
p extends it to every matrix, including repeated eigenvalues, Jordan
blocks and noncyclic scalar matrices. Evaluating on companions proves
uniqueness of a. Conversely any continuous a yields (2). Thus precisely
all continuous compatible rules are

    F(A,G) = A [sum_{k=1}^n a_k(p(AᵀG)) (AᵀG)^(k−1)]ᵀ. (6)

Pairing (6) with G gives q(H)=a(p(H))·p(H). Since every p is realized
by a real companion, universal descent is equivalent to

    a(p)·p ≥ 0 for every p∈R^n.                           (7)

This argument uses no extension of a compact-group smooth theorem to a
noncompact continuous setting.

## Forced entire zero update, and a matching construction

If a(0)=v≠0, continuity gives

    a(−sv)·(−sv) = −s (||v||²+o(1)) < 0

for sufficiently small s>0, contradicting (7). Therefore a(0)=0.
Newton's recursion shows p(H)=0 iff the characteristic polynomial is
x^n; Cayley–Hamilton then gives H^n=0. The reverse implication follows
because all eigenvalues of a nilpotent are zero. Consequently

    AᵀG nilpotent  ⇒  F(A,G)=0.                           (8)

This is zero update, stronger than a zero loss derivative. At W=I,
N=E12 and invertible target T=I−N, the quadratic loss
L(W)=||W−T||_F²/2 has gradient N≠0 and value 1/2. Every compatible
descending rule stops there. Dense GD takes I to I−ηN with loss
(1−η)²/2, equal to 0.405 at η=0.1.
For any factorization W=P_i A_i Q_i and ordinary local gradient
G_i=P_iᵀGQ_iᵀ,

    A_iᵀG_i = Q_i⁻ᵀ (WᵀG) Q_iᵀ.                        (9)

Thus every gate argument is similar to WᵀG and the obstruction holds
in every factorization. Continuity proves only the zero vector field at
that point. Local Lipschitz regularity gives uniqueness of the stationary
local ODE solution; neither global existence nor perpetual invertibility
is asserted.

Take a(p)=p. The witness is

    K_*(H) = sum_{k=1}^n tr(H^k) (H^(k−1))ᵀ,
    F_*(A,G) = A K_*(AᵀG).

Trace invariance and covariance of powers prove (2), and direct pairing gives

    ⟨G,F_*(A,G)⟩_F = sum_{k=1}^n tr((AᵀG)^k)^2.          (10)

This is strictly positive precisely off the nilpotent cone, proving
sharpness of the forced zero set. The central witness tr(AᵀG)A has pairing
tr(AᵀG)^2 and a larger stall set: H=diag(1,−1) is nonnilpotent yet has
zero trace. The compatible bad control AGᵀA has pairing tr((AᵀG)^2),
which equals −2 for A=I and G=[[0,1],[−1,0]]. The zero control always
stalls. Neither invalid control may enter candidate selection. Compatible
witnesses have a different identity response from calibrated competitors;
their small fields must not be treated as superior learning.

## Sharp polynomial degree and Lipschitz slowdown

If K is polynomial of degree d, then q(H)=⟨H,K(H)⟩_F is a
similarity invariant polynomial of degree at most d+1. Restrict it to

    B(z)=sum_{i<n} z_i E_{i,i+1} + z_n E_{n,1}.

Conjugation by a positive diagonal matrix scales z_i by s_{i+1}/s_i
(cyclic indices). Polynomial invariance forces each surviving monomial's
exponents to be equal: the exponent of each independent s_i is zero.
Hence q(B(z))=P(z_1…z_n), with degree(P)≤floor((d+1)/n).
The constant term is zero because q(0)=0. If d<2n−1 then P is at
most linear; nonnegativity for both signs of z_1…z_n forces its linear
coefficient to vanish. This contradicts strict descent at invertible
cycles. Thus d≥2n−1. K_* attains this degree: its kth term has degree
2k−1, and the last term is nonzero, for example at H=I. This is total
polynomial degree in H, not a computational complexity statement.

Let N_J have superdiagonal ones and H_s=N_J+sE_{n1}. It is exactly
the companion of p_s=(0,…,0,ns); the first n−1 power traces vanish.
By (5), q(H_s)=ns a_n(p_s). If K is locally Lipschitz near N_J,
then a_n(p_s)=Ψ(H_s)_{1n} is O(|s|), since a_n(0)=0 and
||H_s−N_J||_F=|s|. Thus q(H_s)=O(s²). For ε>0 and the cyclic
permutation P with superdiagonal and bottom-left ones, use
D=diag(1,ε⁻¹,…,ε^(−(n−1))). Direct multiplication shows
D⁻¹(εP)D=H_{ε^n}. Similarity invariance yields

    q(εP)=O(ε^(2n)),      q_*(εP)=n² ε^(2n).              (11)

The Lipschitz assumption is specifically needed near the Jordan witness;
continuity alone gives a vanishing coefficient without this rate. Dense GD
at identity has pairing nε². This is a fixed-rule normalization comparison,
not a training benchmark. Multiplying the rule by a fixed large constant
does not remove stalling; dividing by a vanishing invariant requires a
fresh continuity check.

## Exact simultaneous exponential step

Use one immutable old-gradient snapshot for every gate. Put H=WᵀG and
K_i=K(A_iᵀG_i). Equation (9) and (2) give

    K_i = Q_i K(H) Q_i⁻¹.

With E_i=exp(−η m_i K(H)), the proposed step is

    A_i⁺=A_i exp(−η m_i K_i)=A_i Q_i E_i Q_i⁻¹.

The exact product identity, valid for any matrices X_i, is

    product_i (A_i X_i) = W product_i (Q_i⁻¹ X_i Q_i).

It follows by canceling adjacent old suffixes in order (or by induction
on depth). Apply it with X_i=Q_i E_i Q_i⁻¹. All E_i commute because
their exponents are scalar multiples of the same K(H). Therefore

    product_i A_i⁺ = W exp(−η M K(WᵀG)),   M=sum_i m_i.   (12)

This holds at every real η in exact arithmetic, with either determinant
component and arbitrary depth. It is not unconditional finite-step descent:
for differentiable losses, strictly positive pairing implies decrease only
for sufficiently small positive η. Refreshing gradients between gate updates
breaks the old-suffix argument. A generic retraction also need not have the
semigroup property: Cayley(X)=(I−X/2)⁻¹(I+X/2) gives
Cayley(−I/2)=3I/5 but Cayley(−I/4)^2=49I/81. Implemented integration
checks belong to the subsequent integrator task; (12) here is a proof.

## Fixed-ratio identity insertions already force compatibility

Fix one t∈(0,1). If (R) is imposed only for both (A,I) and (I,A),
then respectively

    F(A,G)=tF(A,G)+(1−t)AK(AᵀG),
    F(A,G)=tK(GAᵀ)A+(1−t)F(A,G).

Dividing by the strictly positive 1−t and t yields (1), hence (2) and
full (R) by the converse proof above, for every allocation. Requiring
only one orientation does not yield this deduction. The left metric
AAᵀG satisfies the (A,I) insertion alone with strict descent; the right
metric GAᵀA satisfies (I,A) alone. Both insertions at one fixed ratio
are enough for the full nilpotent obstruction.

## Sharp minimax relaxation for two insertions only

Prescribe K, and restrict consideration to F satisfying F(I,H)=K(H).
For fixed A,G define U=AK(AᵀG), V=K(GAᵀ)A. Write X=F(A,G).
The two positive residuals at positional allocation t are

    D_(A,I)=(1−t)(X−U),     D_(I,A)=t(X−V).               (13)

At t=1/2 the triangle inequality gives
max(||D_(A,I)||,||D_(I,A)||)≥||U−V||/4. The midpoint
F_mid(A,G)=(U+V)/2 attains equality and preserves the prescribed K at
identity. It is continuous if K is continuous. If K universally descends,

    ⟨G,F_mid(A,G)⟩ = (⟨AᵀG,K(AᵀG)⟩
                       +⟨GAᵀ,K(GAᵀ)⟩)/2 ≥ 0.

If K strictly descends at every nonzero H, invertible A makes this strict
for nonzero G.

For unequal fixed t, if the maximum in (13) is at most r, then
||U−V||≤r/(1−t)+r/t=r/[t(1−t)]. Equality is attained at

    X_t=(1−t)U+tV,    r_min=t(1−t)||U−V||.                (14)

The same formula defines a global identity-preserving continuous rule,
with the corresponding weighted descent property. Its coefficients are
reversed relative to the positional child weights; this matters in tests.

For the supremum over all positive allocations and both orientations,
the supremum in (13) is max(||X−U||,||X−V||), since t can tend to either
endpoint. Its minimum is ||U−V||/2, attained by the midpoint. This is a
supremum/limit statement; endpoints are excluded. Equal-mass tests do not
test this larger allocation supremum. All these minimax claims concern two
identity insertions, with prescribed K. They say nothing about minimax
performance over arbitrary B,C.

With Euclidean calibration K(H)=H, the midpoint is the symmetric metric

    F_sym(A,G)=(AAᵀG+GAᵀA)/2,
    ⟨G,F_sym(A,G)⟩=(||AᵀG||_F²+||GAᵀ||_F²)/2>0        (15)

for nonzero G. Therefore the infimum ||AAᵀG−GAᵀA||/4 is attained
within continuous universally strictly descending rules. For a
nonnegative simplex blend w_0G+w_LAAᵀG+w_RGAᵀA, each constituent
pairing is positive at nonzero G, so the blend strictly descends as well.
Dividing any calibrated family by ||A||_F²/n preserves calibration and
strict positivity, but defines a distinct rule. No epsilon or damping is
implicit. Compatible witnesses remain raw in the API.

## Normalization-safe shear and finite-gain bound

Let A=diag(1,κ⁻¹,1,…,1), N=E12 and κ≥1. Then ||A||_2=||N||_F=1,
condition(A)=κ. For K(H)=H, U=N and V=κ⁻²N. Thus the equal-mass
minimum is (1−κ⁻²)/4. For κ=(1,2,10,100) it is respectively
(0,0.1875,0.2475,0.249975). Raw GD and either one-sided rule have
twice that worst defect. The factor two is an exact result for this
metric, without any general rewrite superiority conclusion.

More generally assume ⟨N,K(N)⟩_F≥μ and
||K(N/κ)||_F≤L/κ. Here AᵀN=N and NAᵀ=N/κ, so

    ⟨N,U⟩=⟨N,K(N)⟩≥μ,
    |⟨N,V⟩|=|⟨N/κ,K(N/κ)⟩|≤L/κ².

Since ||N||_F=1, ||U−V||_F≥(μ−L/κ²)_+. Combining with the
equal-mass minimax inequality yields

    max(||D_(A,I)||,||D_(I,A)||) ≥ (μ−L/κ²)_+/4.          (16)

This makes nonvanishing descent and finite gain explicit. Without a
prescribed K or such a constraint, the zero rule trivially minimizes
absolute residual and makes no learning progress.

## General split formula and mandatory adverse example

Set W=BC. Expanding raw symmetric parent and split directions gives

    R_sym = {t WWᵀG + (1−t) GWᵀW − BBᵀGCᵀC}/2.         (17)

Indeed the B child contributes t/2 times BBᵀGCᵀC+GWᵀW,
and the C child contributes (1−t)/2 times WWᵀG+BBᵀGCᵀC;
subtract these from (WWᵀG+GWᵀW)/2. The implementation
`symmetric_residual` evaluates (17) independently of `direction`.

Take B=diag(1,2), C=diag(2,1), G=E12 and t=1/2. Here W=2I.
GD parent and split positive directions both equal G, so its residual
is zero. The raw symmetric parent is 4G, the split is 2.5G, and its
residual is 1.5G. Scalar-normalized symmetric directions remove this
particular discrepancy. Neither that fact nor the two-insertion minimax
theorem establishes superiority on general splits.

A useful restricted equality check is B=bQ, C=cR for orthogonal Q,R
and positive nonunit b,c. Raw left and right parent directions are
b²c²G. Each corresponding pushed child direction also equals b²c²G,
so both residuals and their symmetric average vanish. This does not
impose the same expectation on normalized GD or general factors.

## Numerical evidence and cost boundary

Tests use CPU float64 and small well-conditioned fixture tolerances
rtol=1e−11, atol=1e−13 unless a stricter exact assertion is stated.
The rotated nilpotent audit checks H², traces, direction and pairing
against absolute tolerance, avoiding unstable exact-zero eigenvalue tests.
Deterministic tests include n=1, unrestricted companion coordinates,
repeated eigenvalues/Jordan blocks, weighted cycles with both signs,
trace-square pairing, the central larger stall set, and the bad skew
pairing −2. At ε=0.1 and n=2,3,5,10, measured trace-rule pairing is
compared to n²ε^(2n) with relative error <5e−14; analytic log-values
2 log n+2n log ε are separately retained to distinguish underflow from
a mathematical zero. An n=200 analytic-log control exposes underflow of
the corresponding scalar float64 value without running costly powers.

Supplementary random consistency uses SeedSequence([20261031,1,3]),
namespace development=1, and is distinct from deterministic proof evidence
and protected population draws. No production development, pilot,
confirmation, or training run is consumed here.

`rule_metadata` records categories, candidate eligibility, identity response,
information access, normalization, and reference direction arithmetic.
GD uses zero dense products, left/right two each, symmetric four, blends
two per nonzero metric coefficient, central one, bad two, and trace n+2.
Trace powers stream O(n²) workspace but take O(n⁴) dense arithmetic;
standard metric arithmetic is O(n³). Scalar normalization adds elementwise
squares and a reduction. Input validation additionally copies/checks finite
arrays and uses slogdet for factor invertibility. Those costs must be
charged in timings even though excluded from the direction-product count.
Overflow, nonfinite outputs, and nonfinite/zero normalization scale are
rejected. Underflow/cancellation can still require a numerical failure
policy in later measurements; these tests do not provide a universal
conditioning certificate.

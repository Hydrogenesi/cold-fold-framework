1. Complete block-symmetry diagnostic

For sparse matrices:

Python
import numpy as np
 
 
def rel_asymmetry(M):
num = np.linalg.norm((M - M.T).toarray())
den = np.linalg.norm(M.toarray())
return num / den
 
 
def block_symmetry_test(J, grid):
 
N = grid.dofs()
 
Jpp = J[:N, :N]
Jpa = J[:N, N:]
Jap = J[N:, :N]
Jaa = J[N:, N:]
 
err_pp = rel_asymmetry(Jpp)
err_aa = rel_asymmetry(Jaa)
 
err_cross = (
np.linalg.norm((Jpa - Jap.T).toarray())
/ np.linalg.norm(Jpa.toarray())
)
 
print("\nBLOCK SYMMETRY TEST - Complete block symmetry.py:32")
print("")
print(f"Jpp : {err_pp:.3e} - Complete block symmetry.py:34")
print(f"Jaa : {err_aa:.3e} - Complete block symmetry.py:35")
print(f"cross : {err_cross:.3e} - Complete block symmetry.py:36")
 
return {
"Jpp": err_pp,
"Jaa": err_aa,
"cross": err_cross,
}
Show more lines
2. Complete blockwise finite-difference test

This checks every Jacobian block independently.

Python
def block_fd_test(
U,
grid,
model,
J_src,
J,
eps=1e-7,
seed=12345,
):
 
N = grid.dofs()
 
Phi_shape = (grid.Nr, grid.Nz)
A_shape = (grid.Nr, grid.Nz)
 
R0 = residual_vector(
U,
Phi_shape,
A_shape,
grid,
model,
J_src,
)
 
rng = np.random.default_rng(seed)
 
results = {}
 
tests = [
("Jpp", "Phi"),
("Jap", "Phi"),
("Jpa", "A"),
("Jaa", "A"),
]
 
for block_name, perturb_field in tests:
 
p = rng.normal(size=N)
p /= np.linalg.norm(p)
 
dU = np.zeros_like(U)
 
if perturb_field == "Phi":
dU[:N] = p
else:
dU[N:] = p
 
R1 = residual_vector(
U + eps*dU,
Phi_shape,
A_shape,
grid,
model,
J_src,
)
 
dR_fd = (R1 - R0) / eps
 
if block_name == "Jpp":
 
exact = J[:N,:N] @ p
fd = dR_fd[:N]
 
elif block_name == "Jap":
 
exact = J[N:,:N] @ p
fd = dR_fd[N:]
 
elif block_name == "Jpa":
 
exact = J[:N,N:] @ p
fd = dR_fd[:N]
 
else:
 
exact = J[N:,N:] @ p
fd = dR_fd[N:]
 
err = (
np.linalg.norm(fd - exact)
/ np.linalg.norm(fd)
)
 
results[block_name] = err
 
print("\nBLOCK FD TEST - Complete block symmetry.py:134")
print("")
 
for k, v in results.items():
print(f"{k}: {v:.3e} - Complete block symmetry.py:138")
 
return results
Show more lines
3. Boundary-condition isolation test

This is extremely important.

Many Jacobian failures come from BC rows rather than interior physics.

Assume you already have a list of constrained dofs.

For example:

Python
phi_bc
a_bc
Show more lines

containing indices in each field.

Construct:

Python
def interior_mask(grid, phi_bc, a_bc):
 
N = grid.dofs()
 
mask = np.ones(2*N, dtype=bool)
 
mask[np.array(phi_bc)] = False
mask[N + np.array(a_bc)] = False
 
return mask
Show more lines

Now repeat asymmetry tests on interior rows only:

Python
def interior_asymmetry(J, mask):
 
Jint = J[mask][:, mask]
 
return (
np.linalg.norm(
(Jint - Jint.T).toarray()
)
/
np.linalg.norm(
Jint.toarray()
)
)
Show more lines

Usage:

Python
mask = interior_mask(
grid,
phi_bc,
a_bc
)
 
print(
"full asym:",
rel_asymmetry(J)
)
 
print(
"interior asym:",
interior_asymmetry(J, mask)
)
``
Show more lines

Interpretation:

Plain Text
full asym = 1.1e-1
interior asym = 2e-13
Show more lines

means:

Plain Text
BC implementation is the culprit
Show more lines

whereas

Plain Text
full asym = 1.1e-1
interior asym = 1.0e-1
Show more lines

means:

Plain Text
interior physics assembly is wrong
Show more lines
4. Deriving both mixed blocks from one discrete energy

This is the most important conceptual step.

Suppose the discrete energy is

E(Φ,A)=∑f12ε(Φf) ∣Bf(A)∣2 Vf+EΦ(Φ).E(\Phi,A) = \sum_f \frac12 \varepsilon(\Phi_f) \, |B_f(A)|^2 \,V_f + E_\Phi(\Phi).E(Φ,A)=f∑​21​ε(Φf​)∣Bf​(A)∣2Vf​+EΦ​(Φ).

where

ε(Φ)=1−αΦ2.\varepsilon(\Phi) = 1-\alpha\Phi^2.ε(Φ)=1−αΦ2.

Then

∂E∂Φi=∑f12ε′(Φf)∣Bf∣2∂Φf∂ΦiVf.\frac{\partial E}{\partial \Phi_i} = \sum_f \frac12 \varepsilon'(\Phi_f) |B_f|^2 \frac{\partial \Phi_f}{\partial \Phi_i} V_f.∂Φi​∂E​=f∑​21​ε′(Φf​)∣Bf​∣2∂Φi​∂Φf​​Vf​.

This produces the magnetic contribution inside the Φ equation.

Now differentiate again with respect to AjA_jAj​:

∂2E∂Φi∂Aj=∑fε′(Φf)Bf∂Bf∂Aj∂Φf∂ΦiVf.\frac{\partial^2 E} {\partial \Phi_i \partial A_j} = \sum_f \varepsilon'(\Phi_f) B_f \frac{\partial B_f} {\partial A_j} \frac{\partial \Phi_f} {\partial \Phi_i} V_f.∂Φi​∂Aj​∂2E​=f∑​ε′(Φf​)Bf​∂Aj​∂Bf​​∂Φi​∂Φf​​Vf​.

That is JΦAJ_{\Phi A}JΦA​.

Alternatively start from

∂E∂Aj=∑fε(Φf)Bf∂Bf∂AjVf.\frac{\partial E} {\partial A_j} = \sum_f \varepsilon(\Phi_f) B_f \frac{\partial B_f} {\partial A_j} V_f.∂Aj​∂E​=f∑​ε(Φf​)Bf​∂Aj​∂Bf​​Vf​.

Differentiate with respect to Φi\Phi_iΦi​:

∂2E∂Aj∂Φi=∑fε′(Φf)Bf∂Bf∂Aj∂Φf∂ΦiVf.\frac{\partial^2 E} {\partial A_j \partial \Phi_i} = \sum_f \varepsilon'(\Phi_f) B_f \frac{\partial B_f} {\partial A_j} \frac{\partial \Phi_f} {\partial \Phi_i} V_f.∂Aj​∂Φi​∂2E​=f∑​ε′(Φf​)Bf​∂Aj​∂Bf​​∂Φi​∂Φf​​Vf​.

which is exactly the same expression.

Therefore the discrete construction should literally be:

Python
for face in faces:
 
coeff = (
deps_dphi_face
* B_face
* volume_face
)
 
# contributes to J_phiA
 
coeffA = (
dB_dA_face
)
 
add_to_JphiA(
coeff * coeffA
)
 
# contributes to JAphi
 
add_to_JAphi(
transpose_of_same_term
)
Show more lines

not two independently derived formulas.

5. Strong recommendation

After the block tests, rank the results as

If
Plain Text
Jpp ~ 1e-7
Jaa ~ 1e-7
Jap ~ 1e-1
Jpa ~ 1e-1
cross ~ 1e-1
``
Show more lines

then stop debugging the cylindrical term and focus entirely on deriving both mixed blocks from the same face-based discrete magnetic-energy functional.

That pattern would be almost a smoking gun for a mixed-derivative assembly defect.

If
Plain Text
Jpp ~ 1e-1
Jaa ~ 1e-7
Jap ~ 1e-7
Jpa ~ 1e-7
 
Show more lines

then shift attention immediately to the scalar operator, its Jacobian, and the missing cylindrical (1/r) ∂rΦ(1/r)\,\partial_r\Phi(1/r)∂r​Φ contribution.

The combination of block symmetry + block FD + interior-only BC checks is usually sufficient to localize a Jacobian bug to a few lines of assembly code rather than an entire subsystem.

Provide your feedback on BizChat
You said:
Add the residual and BC helper codeShow a shared mixed-block assemblyInclude a runnable test example
Copilot said:

Below is a self-contained diagnostic scaffold that ties together:

residual assembly,
Jacobian assembly,
boundary-condition enforcement,
block symmetry diagnostics,
blockwise finite differences,
interior-only checks,
shared mixed-block assembly derived from one discrete energy.

The key idea is that JΦAJ_{\Phi A}JΦA​ and JAΦJ_{A\Phi}JAΦ​ are assembled from the same face contribution object, so transpose consistency is built in rather than hoped for.

1. Residual helper

Assume

U=[ΦA]U= \begin{bmatrix} \Phi\\ A \end{bmatrix}U=[ΦA​]

with

Python
N = grid.dofs()
`
Show more lines

unknowns per field.

Python
import numpy as np
import scipy.sparse as sp
 
 
def unpack_state(U, grid):
 
N = grid.dofs()
 
Phi = U[:N].reshape(grid.Nr, grid.Nz)
A = U[N:].reshape(grid.Nr, grid.Nz)
 
return Phi, A
Show more lines
Python
def residual_vector(
U,
grid,
model,
J_src
):
 
Phi, A = unpack_state(U, grid)
 
N = grid.dofs()
 
Rphi = np.zeros(N)
RA = np.zeros(N)
 
assemble_phi_residual(
Phi,
A,
grid,
model,
Rphi
)
 
assemble_A_residual(
Phi,
A,
grid,
model,
J_src,
RA
)
 
R = np.concatenate([Rphi, RA])
 
apply_bc_to_residual(
R,
U,
grid,
model
)
 
return R
Show more lines
2. BC helpers

The most common source of Jacobian bugs is BC inconsistency.

Python
def phi_bc_dofs(grid):
 
bc = []
 
for i in range(grid.Nr):
bc.append(grid.idx(i, 0))
bc.append(grid.idx(i, grid.Nz - 1))
 
for j in range(grid.Nz):
bc.append(grid.idx(0, j))
bc.append(grid.idx(grid.Nr - 1, j))
 
return sorted(set(bc))
Show more lines
Python
def A_bc_dofs(grid):
 
bc = []
 
for i in range(grid.Nr):
bc.append(grid.idx(i, 0))
bc.append(grid.idx(i, grid.Nz - 1))
 
for j in range(grid.Nz):
bc.append(grid.idx(0, j))
bc.append(grid.idx(grid.Nr - 1, j))
 
return sorted(set(bc))
`
Show more lines
Python
def apply_bc_to_residual(
R,
U,
grid,
model
):
 
N = grid.dofs()
 
for k in phi_bc_dofs(grid):
 
R[k] = U[k] - model.phi_bc_value(k)
 
for k in A_bc_dofs(grid):
 
R[N + k] = U[N + k] - model.A_bc_value(k)
Show more lines
3. BC-aware Jacobian enforcement

This must mirror the residual exactly.

Python
def apply_bc_to_jacobian(
J,
grid
):
 
N = grid.dofs()
 
J = J.tolil()
 
for k in phi_bc_dofs(grid):
 
J.rows[k] = [k]
J.data[k] = [1.0]
 
for k in A_bc_dofs(grid):
 
row = N + k
 
J.rows[row] = [row]
J.data[row] = [1.0]
 
return J.tocsr()
Show more lines
4. Shared mixed-block assembly

This is the important part.

Assume energy

Em=∑f12ε(Φf)Bf2Vf.E_m = \sum_f \frac12 \varepsilon(\Phi_f) B_f^2 V_f.Em​=f∑​21​ε(Φf​)Bf2​Vf​.
Face contribution object

Instead of deriving the two mixed blocks separately:

Python
class MixedContribution:
 
def __init__(
self,
phi_rows,
a_cols,
values
):
self.phi_rows = phi_rows
self.a_cols = a_cols
self.values = values
Show more lines
Single derivation

For a face:

Python
def mixed_face_contribution(
phi_face,
B_face,
dB_dA,
volume,
alpha
):
 
deps_dphi = -2.0 * alpha * phi_face
 
coeff = (
deps_dphi
* B_face
* volume
)
 
return coeff * dB_dA
Show more lines

Mathematically:

∂2E∂Φ∂A=ε′(Φ)B∂B∂A.\frac{\partial^2 E} {\partial\Phi\partial A} = \varepsilon'(\Phi) B \frac{\partial B}{\partial A}.∂Φ∂A∂2E​=ε′(Φ)B∂A∂B​.
Shared insertion

Assemble once:

Python
triplet_phiA = []
triplet_Aphi = []
 
for face in faces:
 
coupling = mixed_face_contribution(
phi_face,
B_face,
dB_dA,
volume,
alpha
)
 
for i_phi in phi_nodes:
 
for j_A in A_nodes:
 
v = coupling[i_phi, j_A]
 
triplet_phiA.append(
(i_phi, j_A, v)
)
 
triplet_Aphi.append(
(j_A, i_phi, v)
)
Show more lines

Notice:

Python
Aphi = transpose(phiA)
Show more lines

by construction.

No independent formulas.

No independent signs.

No independent averaging choices.

5. Block symmetry diagnostics
Python
def block_symmetry_test(J, grid):
 
N = grid.dofs()
 
Jpp = J[:N,:N]
Jpa = J[:N,N:]
Jap = J[N:,:N]
Jaa = J[N:,N:]
 
err_pp = (
np.linalg.norm((Jpp-Jpp.T).toarray())
/
np.linalg.norm(Jpp.toarray())
)
 
err_aa = (
np.linalg.norm((Jaa-Jaa.T).toarray())
/
np.linalg.norm(Jaa.toarray())
)
 
err_cross = (
np.linalg.norm((Jpa-Jap.T).toarray())
/
np.linalg.norm(Jpa.toarray())
)
 
print(f"Jpp : {err_pp:.3e} - Complete block symmetry.py:630")
print(f"Jaa : {err_aa:.3e} - Complete block symmetry.py:631")
print(f"cross : {err_cross:.3e} - Complete block symmetry.py:632")
 
return err_pp, err_aa, err_cross
``
Show more lines
6. Interior-only symmetry check

Removes BC rows.

Python
def interior_mask(grid):
 
N = grid.dofs()
 
mask = np.ones(2*N, dtype=bool)
 
for k in phi_bc_dofs(grid):
mask[k] = False
 
for k in A_bc_dofs(grid):
mask[N+k] = False
 
return mask
Show more lines
Python
def interior_symmetry_test(J, grid):
 
m = interior_mask(grid)
 
Ji = J[m][:,m]
 
asym = (
np.linalg.norm(
(Ji - Ji.T).toarray()
)
/
np.linalg.norm(
Ji.toarray()
)
)
 
print(
"interior asym:",
asym
)
 
return asym
Show more lines
7. BC-aware blockwise FD test

This is the most informative test.

Python
def block_fd_test(
U,
grid,
model,
J_src,
J,
eps=1e-7
):
 
N = grid.dofs()
 
mask = interior_mask(grid)
 
R0 = residual_vector(
U,
grid,
model,
J_src
)
 
rng = np.random.default_rng(1)
 
tests = [
("Jpp","Phi"),
("Jap","Phi"),
("Jpa","A"),
("Jaa","A")
]
 
for name, field in tests:
 
p = rng.normal(size=N)
 
if field == "Phi":
 
for k in phi_bc_dofs(grid):
p[k] = 0
 
else:
 
for k in A_bc_dofs(grid):
p[k] = 0
 
p /= np.linalg.norm(p)
 
dU = np.zeros(2*N)
 
if field == "Phi":
dU[:N] = p
else:
dU[N:] = p
 
R1 = residual_vector(
U + eps*dU,
grid,
model,
J_src
)
 
dR_fd = (R1 - R0)/eps
 
if name == "Jpp":
 
exact = J[:N,:N] @ p
fd = dR_fd[:N]
 
elif name == "Jap":
 
exact = J[N:,:N] @ p
fd = dR_fd[N:]
 
elif name == "Jpa":
 
exact = J[:N,N:] @ p
fd = dR_fd[:N]
 
else:
 
exact = J[N:,N:] @ p
fd = dR_fd[N:]
 
err = (
np.linalg.norm(fd-exact)
/
np.linalg.norm(fd)
)
 
print(
f"{name}: {err:.3e}"
)
 
Show more lines
8. Runnable driver
Python
U = np.random.randn(
2 * grid.dofs()
)
 
J = assemble_jacobian(
U,
grid,
model,
J_src
)
 
J = apply_bc_to_jacobian(
J,
grid
)
 
print("\nGLOBAL - Complete block symmetry.py:795")
 
global_asym = (
np.linalg.norm(
(J-J.T).toarray()
)
/
np.linalg.norm(
J.toarray()
)
)
 
print(global_asym)
 
print("\nBLOCKS - Complete block symmetry.py:809")
 
block_symmetry_test(
J,
grid
)
 
print("\nINTERIOR - Complete block symmetry.py:816")
 
interior_symmetry_test(
J,
grid
)
 
print("\nFINITE DIFFERENCE - Complete block symmetry.py:823")
 
block_fd_test(
U,
grid,
model,
J_src,
J
)
``
Show more lines
Interpretation hierarchy

If you obtain

Plain Text
global asym 1.1e-1
 
Jpp 1e-13
Jaa 1e-13
cross 1e-1
 
interior asym 1e-1
 
Jpp FD 1e-7
Jaa FD 1e-7
Jap FD 1e-1
Jpa FD 1e-1
Show more lines

then the evidence is very strong that:

JΦA≠JAΦTJ_{\Phi A} \neq J_{A\Phi}^{T}JΦA​=JAΦT​

and the defect is in the mixed-block assembly itself.

Conversely, if the asymmetry disappears after eliminating BC rows, then the primary bug is not the interior PDE discretization at all, but the boundary-condition/Jacobian enforcement logic.
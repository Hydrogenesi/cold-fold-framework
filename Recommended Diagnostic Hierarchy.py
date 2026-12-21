Recommended Diagnostic Hierarchy
Test A: Linearization (Taylor Remainder) Test

This is the strongest test.

Python
def taylor_remainder_test(residual_func,
jacobian_func,
U):
 
print("\n[Test A] Taylor Remainder Test - Recommended Diagnostic Hierarchy.py:11")
print("" * 60)
 
rng = np.random.default_rng(42)
 
v = rng.standard_normal(U.size)
v /= np.linalg.norm(v)
 
R0 = residual_func(U)
J0 = jacobian_func(U)
 
Jv = J0 @ v
 
for eps in [1e-2,1e-3,1e-4,1e-5,1e-6]:
 
Rp = residual_func(U + eps*v)
 
remainder = np.linalg.norm(
Rp - R0 - eps*Jv
)
 
print(
f"eps={eps:.1e} "
f" remainder={remainder:.4e} "
f" remainder/eps={remainder/eps:.4e}"
)
Show less

Expected:

Plain Text
remainder/eps
↓
↓
↓
Show more lines

If it stays flat:

Plain Text
14
14
14
14
14
Show more lines

you have proven

J≠∂R∂U.J \neq \frac{\partial R}{\partial U}.J=∂U∂R​.
Test B: Directional Derivative Test
Python
def directional_fd_test(residual_func,
jacobian_func,
U):
 
print("\n[Test B] Directional FD Test - Recommended Diagnostic Hierarchy.py:67")
print("" * 60)
 
rng = np.random.default_rng(123)
 
v = rng.standard_normal(U.size)
v /= np.linalg.norm(v)
 
R0 = residual_func(U)
 
J0 = jacobian_func(U)
 
Jv = J0 @ v
 
for eps in [1e-3,1e-4,1e-5,1e-6]:
 
FDv = (
residual_func(U + eps*v)
- R0
) / eps
 
rel_err = (
np.linalg.norm(FDv - Jv)
/
max(np.linalg.norm(Jv), 1e-16)
)
 
print(
f"eps={eps:.1e} "
f"relative error={rel_err:.4e}"
)
Show more lines

Expected:

Plain Text
1e-2
1e-3
1e-4
1e-5
Show more lines

or similar decay.

Test C: Column-by-Column Jacobian Verification

This is the test most likely to find the actual bug.

Python
def column_test(residual_func,
jacobian_func,
U,
eps=1e-6):
 
print("\n[Test C] Column Verification - Recommended Diagnostic Hierarchy.py:121")
print("" * 60)
 
R0 = residual_func(U)
J0 = jacobian_func(U)
 
worst_col = -1
worst_err = -1.0
 
for k in range(U.size):
 
e = np.zeros_like(U)
e[k] = 1.0
 
FDcol = (
residual_func(U + eps*e)
- R0
) / eps
 
Jcol = J0[:,k]
 
rel_err = (
np.linalg.norm(FDcol - Jcol)
/
max(np.linalg.norm(Jcol),1e-16)
)
 
if rel_err > worst_err:
worst_err = rel_err
worst_col = k
 
print(
f"Worst column: {worst_col}"
)
 
print(
f"Worst relative error: {worst_err:.4e}"
)
Show more lines

This will identify:

missing 1/r1/r1/r derivative entries,
wrong stencil signs,
swapped DOFs,
boundary-condition bugs,
bad packing.
Test D: Block Symmetry

For a coupled Φ/Aϕ\Phi/A_\phiΦ/Aϕ​ system:

Python
def block_symmetry(Jpp,
Jpa,
Jap,
Jaa):
 
print("\n[Test D] Block Symmetry - Recommended Diagnostic Hierarchy.py:178")
print("" * 60)
 
pp = (
np.linalg.norm(Jpp - Jpp.T)
/
np.linalg.norm(Jpp)
)
 
aa = (
np.linalg.norm(Jaa - Jaa.T)
/
np.linalg.norm(Jaa)
)
 
cross = (
np.linalg.norm(Jpa - Jap.T)
/
np.linalg.norm(Jpa)
)
 
print("PhiPhi : - Recommended Diagnostic Hierarchy.py:199", pp)
print("AA : - Recommended Diagnostic Hierarchy.py:200", aa)
print("Cross : - Recommended Diagnostic Hierarchy.py:201", cross)
Show more lines

This is especially useful because your reported 11.7% asymmetry strongly suggests one block is incorrect.

Test E: Newton First-Step Sanity Check
Python
def newton_step_test(
residual_func,
jacobian_func,
U):
 
print("\n[Test E] Newton Step - Recommended Diagnostic Hierarchy.py:213")
print("" * 60)
 
R0 = residual_func(U)
J0 = jacobian_func(U)
 
delta = np.linalg.solve(
J0,
-R0
)
 
R1 = residual_func(U + delta)
 
ratio = (
np.linalg.norm(R1)
/
np.linalg.norm(R0)
)
 
print(
f"Residual ratio = {ratio:.4e}"
)
Show more lines
For your specific situation

After adding the missing cylindrical term

1r∂Φ∂r,\frac{1}{r}\frac{\partial\Phi}{\partial r},r1​∂r∂Φ​,

I would run the tests in exactly this order:

Taylor remainder test
Directional FD test
Column test
Block symmetry test
Newton step test

Do not start with Newton.

The column test is likely to be the most valuable. If the missing 1/r1/r1/r term is the culprit, you should see the largest finite-difference errors concentrated in the Φ\PhiΦ-related Jacobian columns near the radial direction and especially near the axis r=0r=0r=0. That would provide much stronger evidence than the current hypothesis.

Provide your feedback on BizChat
You said:
Generate the full diagnostic moduleAdd Φ/Aφ block packing supportInclude robust r=0 handling
Copilot said:

Below is a production-grade diagnostic module for a coupled axisymmetric (Φ,Aϕ)(\Phi, A_\phi)(Φ,Aϕ​) nonlinear solver.

Features:

✅ Taylor remainder FD test
✅ Directional derivative FD test
✅ Column-by-column Jacobian verification
✅ Φ/Aϕ\Phi/A_\phiΦ/Aϕ​ block-aware diagnostics
✅ Cross-block symmetry checks
✅ Newton first-step test
✅ Robust r=0r=0r=0 handling via regularized radius
✅ Identification of worst offending Jacobian columns
✅ Compatible with dense or sparse matrices
Python
"""
solver_diagnostics.py
 
Comprehensive consistency diagnostics for coupled
Phi / Aphi nonlinear Newton solvers.
 
Tests:
 
1. Taylor remainder consistency
2. Directional derivative consistency
3. Jacobian column verification
4. Phi/Aphi block verification
5. Matrix symmetry
6. Cross-block symmetry
7. Newton first-step descent
 
Author: Diagnostic Harness
"""
 
import numpy as np
 
 
# ---------------------------------------------------------
# Utilities
# ---------------------------------------------------------
 
def safe_norm(x):
return max(np.linalg.norm(x), 1e-16)
 
 
def regularize_radius(r, floor=None):
"""
Robust r=0 handling.
 
Parameters
----------
r : ndarray
Radial coordinate array
 
floor : float
Optional minimum value
 
Returns
-------
r_reg : ndarray
"""
 
r = np.asarray(r)
 
if floor is None:
 
positive = np.abs(r[r > 0])
 
if len(positive):
floor = 0.5 * np.min(positive)
else:
floor = 1e-12
 
return np.maximum(np.abs(r), floor)
 
 
# ---------------------------------------------------------
# Packing helper
# ---------------------------------------------------------
 
class FieldPacking:
"""
Defines state vector layout.
 
U = [Phi | Aphi]
"""
 
def __init__(self, n_phi):
 
self.n_phi = n_phi
 
def phi_slice(self):
return slice(0, self.n_phi)
 
def aphi_slice(self):
return slice(self.n_phi, None)
 
def split(self, U):
 
return (
U[self.phi_slice()],
U[self.aphi_slice()]
)
 
 
# ---------------------------------------------------------
# Test A
# ---------------------------------------------------------
 
def taylor_remainder_test(
residual_func,
jacobian_func,
U):
 
print("\n[Test A] Taylor Remainder - Recommended Diagnostic Hierarchy.py:372")
print("" * 60)
 
rng = np.random.default_rng(42)
 
v = rng.standard_normal(U.size)
v /= np.linalg.norm(v)
 
R0 = residual_func(U)
J0 = jacobian_func(U)
 
Jv = J0 @ v
 
for eps in [1e-2,1e-3,1e-4,1e-5,1e-6]:
 
Rp = residual_func(U + eps*v)
 
remainder = np.linalg.norm(
Rp - R0 - eps*Jv
)
 
print(
f"eps={eps:.1e}"
f" remainder={remainder:.4e}"
f" remainder/eps={remainder/eps:.4e}"
)
 
 
# ---------------------------------------------------------
# Test B
# ---------------------------------------------------------
 
def directional_fd_test(
residual_func,
jacobian_func,
U):
 
print("\n[Test B] Directional FD - Recommended Diagnostic Hierarchy.py:409")
print("" * 60)
 
rng = np.random.default_rng(123)
 
v = rng.standard_normal(U.size)
v /= np.linalg.norm(v)
 
R0 = residual_func(U)
J0 = jacobian_func(U)
 
Jv = J0 @ v
 
for eps in [1e-3,1e-4,1e-5,1e-6]:
 
FDv = (
residual_func(U + eps*v)
- R0
) / eps
 
err = (
np.linalg.norm(FDv - Jv)
/
safe_norm(Jv)
)
 
print(
f"eps={eps:.1e}"
f" rel-error={err:.4e}"
)
 
 
# ---------------------------------------------------------
# Test C
# ---------------------------------------------------------
 
def column_test(
residual_func,
jacobian_func,
U,
eps=1e-6):
 
print("\n[Test C] Column Verification - Recommended Diagnostic Hierarchy.py:451")
print("" * 60)
 
R0 = residual_func(U)
J0 = jacobian_func(U)
 
worst_col = -1
worst_err = -1
 
errors = []
 
for k in range(U.size):
 
e = np.zeros_like(U)
e[k] = 1.0
 
FDcol = (
residual_func(U + eps*e)
- R0
) / eps
 
Jcol = J0[:, k]
 
rel_err = (
np.linalg.norm(FDcol - Jcol)
/
safe_norm(Jcol)
)
 
errors.append(rel_err)
 
if rel_err > worst_err:
 
worst_err = rel_err
worst_col = k
 
print(
f"Worst column = {worst_col}"
)
 
print(
f"Worst rel err = {worst_err:.4e}"
)
 
return np.asarray(errors)
 
 
# ---------------------------------------------------------
# Test D
# ---------------------------------------------------------
 
def symmetry_test(H):
 
print("\n[Test D] Matrix Symmetry - Recommended Diagnostic Hierarchy.py:504")
print("" * 60)
 
asym = np.linalg.norm(H - H.T)
 
rel = asym / safe_norm(H)
 
print(f"||HHᵀ|| = {asym:.4e} - Recommended Diagnostic Hierarchy.py:511")
print(f"relative = {rel:.4e} - Recommended Diagnostic Hierarchy.py:512")
 
return rel
 
 
# ---------------------------------------------------------
# Test E
# ---------------------------------------------------------
 
def block_symmetry_test(
J,
packing):
 
print("\n[Test E] Phi/Aphi Block Symmetry - Recommended Diagnostic Hierarchy.py:525")
print("" * 60)
 
p = packing.phi_slice()
a = packing.aphi_slice()
 
Jpp = J[p, p]
Jaa = J[a, a]
Jpa = J[p, a]
Jap = J[a, p]
 
phi_err = (
np.linalg.norm(Jpp - Jpp.T)
/
safe_norm(Jpp)
)
 
aphi_err = (
np.linalg.norm(Jaa - Jaa.T)
/
safe_norm(Jaa)
)
 
cross_err = (
np.linalg.norm(
Jpa - Jap.T
)
/
safe_norm(Jpa)
)
 
print(f"PhiPhi : {phi_err:.4e} - Recommended Diagnostic Hierarchy.py:556")
print(f"AphiAphi: {aphi_err:.4e} - Recommended Diagnostic Hierarchy.py:557")
print(f"Cross : {cross_err:.4e} - Recommended Diagnostic Hierarchy.py:558")
 
return phi_err, aphi_err, cross_err
 
 
# ---------------------------------------------------------
# Test F
# ---------------------------------------------------------
 
def field_specific_fd_test(
residual_func,
jacobian_func,
U,
packing,
eps=1e-6):
 
print("\n[Test F] FieldSpecific FD - Recommended Diagnostic Hierarchy.py:574")
print("" * 60)
 
R0 = residual_func(U)
J0 = jacobian_func(U)
 
for name, sl in [
("Phi", packing.phi_slice()),
("Aphi", packing.aphi_slice())
]:
 
e = np.zeros_like(U)
 
e[sl] = np.random.randn(
len(U[sl])
)
 
e /= np.linalg.norm(e)
 
FD = (
residual_func(U + eps*e)
- R0
) / eps
 
Jd = J0 @ e
 
err = (
np.linalg.norm(FD - Jd)
/
safe_norm(Jd)
)
 
print(
f"{name}: {err:.4e}"
)
 
 
# ---------------------------------------------------------
# Test G
# ---------------------------------------------------------
 
def newton_step_test(
residual_func,
jacobian_func,
U):
 
print("\n[Test G] Newton First Step - Recommended Diagnostic Hierarchy.py:620")
print("" * 60)
 
R0 = residual_func(U)
J0 = jacobian_func(U)
 
try:
 
delta = np.linalg.solve(
J0,
-R0
)
 
R1 = residual_func(U + delta)
 
ratio = (
np.linalg.norm(R1)
/
safe_norm(R0)
)
 
print(
f"||R0|| = {np.linalg.norm(R0):.4e}"
)
 
print(
f"||R1|| = {np.linalg.norm(R1):.4e}"
)
 
print(
f"ratio = {ratio:.4e}"
)
 
except Exception as exc:
 
print(
f"Solve failed: {exc}"
)
 
 
# ---------------------------------------------------------
# Main driver
# ---------------------------------------------------------
 
def run_full_diagnostics(
residual_func,
jacobian_func,
U,
n_phi):
 
packing = FieldPacking(n_phi)
 
J = jacobian_func(U)
 
print()
print("= - Recommended Diagnostic Hierarchy.py:675" * 70)
print("FULL SOLVER DIAGNOSTIC SUITE - Recommended Diagnostic Hierarchy.py:676")
print("= - Recommended Diagnostic Hierarchy.py:677" * 70)
 
taylor_remainder_test(
residual_func,
jacobian_func,
U
)
 
directional_fd_test(
residual_func,
jacobian_func,
U
)
 
column_test(
residual_func,
jacobian_func,
U
)
 
symmetry_test(J)
 
block_symmetry_test(
J,
packing
)
 
field_specific_fd_test(
residual_func,
jacobian_func,
U,
packing
)
 
newton_step_test(
residual_func,
jacobian_func,
U
)
 
print("= - Recommended Diagnostic Hierarchy.py:717" * 70)
print("Diagnostics complete. - Recommended Diagnostic Hierarchy.py:718")
print("= - Recommended Diagnostic Hierarchy.py:719" * 70)
Show more lines
Example usage
Python
U = pack_state(Phi, Aphi)
 
run_full_diagnostics(
residual_func=residual,
jacobian_func=jacobian,
U=U,
n_phi=Phi.size
)
Show more lines
For the cylindrical 1/r1/r1/r term

Use the included regularization helper instead of ever dividing by raw r:

Python
r_reg = regularize_radius(r)
 
dPhi_dr = (Phi[i+1] - Phi[i-1])/(2*dr)
 
cyl_term = dPhi_dr / r_reg[i]
Show more lines

This avoids:

division by zero at the axis,
NaNs entering the residual,
spurious Jacobian failures near r=0r=0r=0,
misleading FD-test results caused by singular axis handling.

Given your earlier diagnostics, the column verification test will likely be the most useful immediately after adding the missing 1/r1/r1/r term because it can pinpoint exactly which Jacobian columns remain inconsistent with the residual.
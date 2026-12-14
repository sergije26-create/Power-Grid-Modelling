"""
Three-bus grid driven by a synthetic AI data-centre load, in place of the load-altering attack.
Grid model and parameters: Amini et al. (2018), Eq. (11) with K^L = 0.
Load model: Ko & Zhu (2025), Eqs. 1-12 and Table I.
"""
import numpy as np
import matplotlib.pyplot as plt
from scipy.linalg import expm

# ======================================================================
# 1. Grid: same parameters as 3bus_UnderCyberAttack.py
# ======================================================================
m  = np.array([0.125, 0.034])     # inertia
d  = np.array([0.125, 0.068])     # damping
KP = np.array([-2.0, -9.0])       # governor (proportional) gain
KI = np.array([-35.0, -40.0])     # load-frequency (integral) gain
b12, b13, b23 = 10.0, 12.0, 8.0   # line susceptances

B_GG = np.array([[-(b12 + b13), b12],
                 [b12, -(b12 + b23)]])
B_GL = np.array([[b13], [b23]])
B_LG = B_GL.T
B_LL = np.array([[-(b13 + b23)]])
f_nom = 60.0

# Eq. (11) with K^L = 0, after eliminating the load-bus angle θ3
Td = -np.linalg.solve(B_LL, B_LG)                 # θ3 = Td δ - (B_LL)^-1 eps
Minv = np.diag(1 / m)
A = np.block([[np.zeros((2, 2)), np.eye(2)],
              [Minv @ (np.diag(KI) - B_GG - B_GL @ Td), Minv @ np.diag(KP - d)]])
b = np.concatenate([np.zeros(2), Minv @ (B_GL @ np.linalg.solve(B_LL, [1.0]))])

lam = np.linalg.eigvals(A)
osc = lam[np.argmax(lam.imag)]
print("eigenvalues (no attack):", np.round(lam, 2))
print(f"grid oscillation mode: {osc.imag / (2 * np.pi):.2f} Hz, "
      f"damping ratio {-osc.real / abs(osc):.2f}")

# ======================================================================
# 2. Data-centre load: Eqs. 1-12 with the paper's Table I parameters
# ======================================================================
TRAINING = dict(f=(0.5, 1.5), r=(0.55, 0.80), mu_low=0.3, sig_lvl=0.05,
                s_high=(0.02, 0.05), s_low=(0.01, 0.03))
FINETUNE = dict(f=(0.3, 0.7), r=(0.70, 0.90), mu_low=0.8, sig_lvl=0.03,
                s_high=(0.01, 0.03), s_low=(0.005, 0.02))


def one_workload(P_hat, t, prm, rng):
    """One job's power over time (Eqs. 1-5 for training, 6-10 for fine-tuning)."""
    f0 = rng.uniform(*prm["f"])               # its rhythm, fixed for the job
    s_high = rng.uniform(*prm["s_high"])      # fast-noise levels, fixed for the job
    s_low = rng.uniform(*prm["s_low"])
    P = np.empty_like(t)
    t_start = -rng.uniform(0, 1 / f0)         # random start so jobs are not aligned
    while t_start < t[-1]:
        T = 1 / (f0 * (1 + rng.normal(0, 0.1)))            # Eq. 1: cycle length
        T_high = rng.uniform(*prm["r"]) * T                # Eqs. 2-3: compute part
        high = 1 + rng.normal(0, prm["sig_lvl"])           # 1 + Δ_up
        low = 1 - rng.normal(prm["mu_low"], prm["sig_lvl"])  # 1 - Δ_down
        in_high = (t >= t_start) & (t < t_start + T_high)
        in_low = (t >= t_start + T_high) & (t < t_start + T)
        P[in_high] = P_hat * (high + rng.normal(0, s_high, in_high.sum()))   # Eq. 4
        P[in_low] = P_hat * (low + rng.normal(0, s_low, in_low.sum()))       # Eq. 5
        t_start += T
    return P


def datacentre_load(t, P_AI, rng):
    """Eq. 11: 1 large training + 2 small training + 2 fine-tuning, ratio 9 : 0.5 : 0.5."""
    large = one_workload(0.90 * P_AI, t, TRAINING, rng)
    small = sum(one_workload(0.025 * P_AI, t, TRAINING, rng) for _ in range(2))
    fine = sum(one_workload(0.025 * P_AI, t, FINETUNE, rng) for _ in range(2))
    return large + small + fine


dt, t_end = 0.01, 20.0
t = np.arange(0, t_end, dt)
P_AI_size = 0.2        # 1 pu data centre: 20% is the fluctuating AI part (paper Sec. IV-A)
P_dc = datacentre_load(t, P_AI_size, np.random.default_rng(7))
eps = P_dc - P_dc.mean()     # the steady part is already in the equilibrium

# ======================================================================
# 3. Simulate x' = A x + b eps(t)   (exact for an input held constant over each step)
# ======================================================================
E = expm(np.block([[A, b[:, None]], [np.zeros((1, 5))]]) * dt)
Phi, Gam = E[:4, :4], E[:4, 4]
x = np.zeros((t.size, 4))
for k in range(t.size - 1):
    x[k + 1] = Phi @ x[k] + Gam * eps[k]
theta3 = (Td @ x[:, :2].T).ravel() - eps / B_LL[0, 0]

# ======================================================================
# 4. Plot: the load, then frequency and bus angles
# ======================================================================
cols = ["#2a78d6", "#eb6834", "#1baf7a"]
fig, axes = plt.subplots(3, 1, figsize=(11, 8.5), sharex=True)

axes[0].plot(t, P_dc, color="#52514e", lw=1)
axes[0].set_ylabel("power (pu)")
axes[0].set_title("Data-centre AI load at bus 3", loc="left")

for i in range(2):
    axes[1].plot(t, f_nom * (1 + x[:, 2 + i]), color=cols[i], lw=1.4, label=f"ω{i+1} (gen {i+1})")
axes[1].set_ylabel("frequency (Hz)")
axes[1].set_title("Generator frequencies", loc="left")

axes[2].plot(t, np.degrees(x[:, 0]), color=cols[0], lw=1.4, label="δ1 (gen 1)")
axes[2].plot(t, np.degrees(x[:, 1]), color=cols[1], lw=1.4, label="δ2 (gen 2)")
axes[2].plot(t, np.degrees(theta3), color=cols[2], lw=1.4, label="θ3 (load bus 3)")
axes[2].set_ylabel("angle (deg)")
axes[2].set_title("Bus angles", loc="left")
axes[2].set_xlabel("time (s)")

for ax in axes:
    ax.grid(alpha=0.3)
for ax in axes[1:]:
    ax.legend(frameon=False, fontsize=8, loc="upper right", ncol=3)
fig.suptitle("Task 3: data-centre load in place of the attack (K^L = 0)", x=0.01, ha="left")
fig.tight_layout()
fig.savefig("eq11_datacentre.png", dpi=160)
plt.show()

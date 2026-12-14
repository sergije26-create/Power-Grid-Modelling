"""
Three-bus grid under a dynamic load-altering attack (D-LAA), following Amini et al. (2018).
Compromised load at bus 3 follows generator 1 frequency with gain K^L. The script finds the
critical gain K^L* where the system becomes unstable and simulates a stable and an unstable case.

Eq. (11) of Amini et al., descriptor form:

    [ I 0 0 ] [ δ' ]   [    0          I        0   ] [ δ ]   [      0        ]
    [ 0 M 0 ] [ ω' ] = [ K^I - B^GG  K^P - D  -B^GL ] [ ω ] + [      0        ]
    [ 0 0 0 ] [ θ' ]   [   B^LG      -K^L      B^LL ] [ θ ]   [ P^L + ε^L     ]
"""
import numpy as np
from scipy.integrate import solve_ivp
import matplotlib.pyplot as plt

# ---------------- parameters (pu). Generator data from the paper's case study
m  = np.array([0.125, 0.034])     # inertia for each generator
d  = np.array([0.125, 0.068])     # damping
KP = np.array([-2.0, -9.0])       # turbine-governor (proportional) gain
KI = np.array([-35.0, -40.0])     # load-frequency (integral) gain
b12, b13, b23 = 10.0, 12.0, 8.0   # line susceptances

B_GG = np.array([[-(b12 + b13), b12],
                 [b12, -(b12 + b23)]])
B_GL = np.array([[b13],
                 [b23]])
B_LG = B_GL.T # transpose = mirrored
B_LL = np.array([[-(b13 + b23)]])

# Sign convention for B.
#   B_SIGN = +1 : B = Im(Y-bus) (diagonal negative). This is what the paper's numbers use;
#                 with it, Eq. (11) reproduces the paper's poles (12) and Table I exactly.
#   B_SIGN = -1 : B = -Im(Y-bus) (diagonal positive, the usual DC power-flow B').
#                 This is the sign under which Eq. (11) is physically consistent.
B_SIGN = +1
B_GG, B_GL, B_LG, B_LL = (B_SIGN * X for X in (B_GG, B_GL, B_LG, B_LL))

victim, sensor = 0, 0             # load bus 3 (only load bus) / generator bus 1
K_attack = 2.0                    # stable example attack gain K^L_31
K_unstable = 5.0                  # unstable example: any value above K^L* (~3.8)
eps = 0.1                         # small load step ε at the victim (pu)
t_eps = 1.0                       # time of the step (s)
f_nom, w_max = 60.0, 0.083        # nominal Hz; protection threshold (5 Hz) in pu


def KL_matrix(k):
    KL = np.zeros((B_LL.shape[0], len(m)))
    KL[victim, sensor] = k
    return KL


def A_matrix(k):
    """x' = A x + b ε, with x = [δ1, δ2, ω1, ω2], after eliminating θ."""
    KL = KL_matrix(k)
    BLLi = np.linalg.inv(B_LL)
    # θ = Td δ + Tw ω + Te ε
    Td, Tw = -BLLi @ B_LG, BLLi @ KL
    Minv = np.diag(1 / m)
    ng = len(m)
    A = np.zeros((2 * ng, 2 * ng))
    A[:ng, ng:] = np.eye(ng)                                    # δ' = ω
    A[ng:, :ng] = Minv @ (np.diag(KI) - B_GG - B_GL @ Td)       # M ω' = (K^I - B^GG) δ ...
    A[ng:, ng:] = Minv @ (np.diag(KP - d) - B_GL @ Tw)          #      + (K^P - D) ω - B^GL θ
    return A


def b_vector():
    e = np.zeros(B_LL.shape[0]); e[victim] = 1.0
    Te = -np.linalg.inv(B_LL) @ e
    ng = len(m)
    b = np.zeros(2 * ng)
    b[ng:] = np.diag(1 / m) @ (-B_GL @ Te)
    return b


def theta(x, k, e):
    ng = len(m)
    rhs = B_LG @ x[:ng] - KL_matrix(k) @ x[ng:] + np.eye(B_LL.shape[0])[victim] * e
    return -np.linalg.solve(B_LL, rhs)


# ---------------- 1. model at the chosen K^L
np.set_printoptions(precision=2, suppress=True)
A = A_matrix(K_attack)
lam = np.linalg.eigvals(A)
print(f"A(K^L = {K_attack}),  x = [δ1, δ2, ω1, ω2]:\n{A}\n")
print("eigenvalues:")
for l in sorted(lam, key=lambda z: z.real):
    print(f"   {l.real:9.2f} {l.imag:+8.2f}j")
print("STABLE" if lam.real.max() < 0 else "UNSTABLE")

# ---------------- 2. sweep K^L
K_sweep = np.linspace(0, 6, 600)
all_lam = np.array([np.linalg.eigvals(A_matrix(k)) for k in K_sweep])
max_re = all_lam.real.max(axis=1)
k_star = K_sweep[np.argmax(max_re > 0)] if (max_re > 0).any() else np.inf
print(f"\nminimum destabilising gain K^L* ~ {k_star:.2f}")

fig, ax1 = plt.subplots(figsize=(6.5, 4.2))
ax1.plot(K_sweep, max_re, color="#2a78d6", lw=2)
ax1.axhline(0, color="k", lw=1)
ax1.axvline(k_star, color="#52514e", lw=1, ls="--")
ax1.annotate(f"K^L* = {k_star:.2f}", (k_star, 0), xytext=(8, 12),
             textcoords="offset points", fontsize=9)
lam_u = np.linalg.eigvals(A_matrix(K_unstable))
ax1.plot(K_attack, lam.real.max(), "o", color="#1baf7a", ms=8, label=f"stable, K^L = {K_attack:g}")
ax1.plot(K_unstable, lam_u.real.max(), "o", color="#d03b3b", ms=8, label=f"unstable, K^L = {K_unstable:g}")
ax1.set_xlabel("attack gain K^L"); ax1.set_ylabel("largest Re(λ)   (> 0 = unstable)")
ax1.set_title("Stability margin vs attack gain", loc="left")
ax1.legend(frameon=False, loc="upper left"); ax1.grid(alpha=0.3)

fig.tight_layout(); fig.savefig("eq11_KL_sweep.png", dpi=160)

# ---------------- 3. time response to the attack
bvec = b_vector()


def simulate(k, t_end=3):
    """Runs the full time span; also records when a generator first hits |ω| = w_max."""
    Ak = A_matrix(k)
    e_of_t = lambda t: eps if t >= t_eps else 0.0
    trip = lambda t, x: w_max - np.abs(x[len(m):]).max()
    trip.terminal = False
    t = np.linspace(0, t_end, 3000)
    sol = solve_ivp(lambda t, x: Ak @ x + bvec * e_of_t(t), (0, t_end), np.zeros(4),
                    t_eval=t, max_step=0.002, rtol=1e-8, atol=1e-10, events=trip)
    t_hit = sol.t_events[0][0] if sol.t_events[0].size else None
    if t_hit is not None:
        print(f"K^L = {k:.2f}: a generator reaches the protection limit at t = {t_hit:.2f} s")
    th = np.array([theta(sol.y[:, i], k, e_of_t(sol.t[i])) for i in range(sol.t.size)])
    return sol.t, sol.y, th[:, 0], t_hit


cols = ["#2a78d6", "#eb6834", "#1baf7a"]
cases = [K_attack, K_unstable]
fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharex=True)
for row, k in enumerate(cases):
    t, x, th3, t_hit = simulate(k)
    tag = "stable" if k < k_star else "unstable"
    ax = axes[row, 0]
    for i in range(2):
        ax.plot(t, f_nom * (1 + x[2 + i]), color=cols[i], lw=1.6, label=f"ω{i+1} (gen {i+1})")
    for s in (+1, -1):
        ax.axhline(f_nom * (1 + s * w_max), color="#d03b3b", lw=1, ls="--")
    if t_hit is None:
        ax.set_ylim(f_nom - 7, f_nom + 7)
    else:   # unstable: let the axis grow with the oscillation, mark where protection would act
        for a in axes[row]:
            a.axvline(t_hit, color="#d03b3b", lw=1, ls=":")
        ax.annotate(f"protection limit reached\n(t = {t_hit:.2f} s)", (t_hit, ax.get_ylim()[1]),
                    xytext=(6, -28), textcoords="offset points", fontsize=8, color="#d03b3b")
    ax.set_ylabel("frequency (Hz)")
    ax.set_title(f"{tag.capitalize()}: K^L = {k:g}, frequency", loc="left")
    ax = axes[row, 1]
    ax.plot(t, np.degrees(x[0]), color=cols[0], lw=1.6, label="δ1 (gen 1)")
    ax.plot(t, np.degrees(x[1]), color=cols[1], lw=1.6, label="δ2 (gen 2)")
    ax.plot(t, np.degrees(th3), color=cols[2], lw=1.6, label="θ3 (load bus 3)")
    ax.set_ylabel("angle (deg)")
    ax.set_title(f"{tag.capitalize()}: K^L = {k:g}, bus angles", loc="left")
    for col, ax in enumerate(axes[row]):
        ax.axvline(t_eps, color="#52514e", lw=0.8, ls=":")
        ax.grid(alpha=0.3)
        ax.legend(frameon=False, fontsize=8, loc="upper left" if row == 1 else ("center right" if col == 0 else "lower right"))
for ax in axes[1]:
    ax.set_xlabel("time (s)")
fig.suptitle(f"Load step of {eps} pu at bus 3 at t = {t_eps} s  (red dashed = ±5 Hz protection limit)",
             x=0.01, ha="left")
fig.tight_layout(); fig.savefig("eq11_time_response.png", dpi=160)
plt.show()

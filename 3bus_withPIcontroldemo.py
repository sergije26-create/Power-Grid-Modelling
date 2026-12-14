import numpy as np
from scipy.integrate import solve_ivp
import matplotlib.pyplot as plt

# 3 Bus Network: bus 1 = generator, buses 2 and 3 = loads
b12, b13, b23 = 10.0, 10.0, 10.0

B_GG = np.array([[b12 + b13]])
B_GL = np.array([[-b12, -b13]])
B_LG = np.array([[-b12], [-b13]])
B_LL = np.array([[b12 + b23, -b23], [-b23, b13 + b23]])

M = np.array([[0.125]])
D = np.array([[0.0]])

# Loads: 1 p.u. each, bus 3 steps up by 0.5 at t = 1 s
def P_L(t):
    return np.array([1.0, 1.5]) if t >= 1.0 else np.array([1.0, 1.0])

def theta(delta, PL):
    return np.linalg.solve(B_LL, -(B_LG @ delta + PL))

def simulate(kp, ki, t_end=5.0, n=2000):
    KP, KI = np.array([[kp]]), np.array([[ki]])

    def rhs(t, x):
        delta, omega = x[0:1], x[1:2]
        th = theta(delta, P_L(t))
        d_omega = np.linalg.solve(M, (KI - B_GG) @ delta + (KP - D) @ omega - B_GL @ th)
        return np.concatenate([omega, d_omega])

    x0 = [P_L(0).sum() / ki, 0.0]   # steady state depends on KI
    t = np.linspace(0, t_end, n)
    sol = solve_ivp(rhs, (0, t_end), x0, method="RK45", max_step=1e-3, t_eval=t)
    return sol.t, sol.y[0], sol.y[1]

def sweep(param_name, values, fixed, col, axes):
    colors = plt.cm.viridis(np.linspace(0, 0.9, len(values)))
    for v, c in zip(values, colors):
        kp, ki = (v, fixed) if param_name == "KP" else (fixed, v)
        t, d, w = simulate(kp, ki)
        lbl = f"{param_name} = {v:g}"
        axes[0, col].plot(t, w, color=c, label=lbl)
        axes[1, col].plot(t, d - d[0], color=c, label=lbl)
        after = t >= 1.0
        print(f"{param_name}={v:6g}  nadir omega={w[after].min():8.4f}  "
              f"final omega={w[-1]:8.4f}  final delta={d[-1]:8.4f}")
    other = "KI" if param_name == "KP" else "KP"
    axes[0, col].set_title(f"Varying {param_name} ({other} = {fixed:g})")

# Values to compare - edit these
KP_values = [-1, -2, -4, -8]
KI_values = [-10, -20, -35, -60]
KI_fixed = -35.0
KP_fixed = -2.0

fig, axes = plt.subplots(2, 2, figsize=(12, 7), sharex=True, sharey="row")
sweep("KP", KP_values, KI_fixed, 0, axes)
sweep("KI", KI_values, KP_fixed, 1, axes)

for ax in axes.flat:
    ax.grid(alpha=0.3)
    ax.axvline(1.0, color="grey", ls=":", lw=1)
for col in range(2):
    axes[0, col].legend(fontsize=8)
    axes[1, col].set_xlabel("time (s)")
axes[0, 0].set_ylabel("omega (frequency deviation)")
axes[1, 0].set_ylabel("delta - delta(0) (rad)")

fig.tight_layout()
plt.show()

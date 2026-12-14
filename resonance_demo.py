"""
Resonance demo: a data-centre load that oscillates at a chosen frequency,
connected to the 2-bus model with PI frequency control.

Model (same as your 2-bus work):
    d(delta)/dt = omega
    M d(omega)/dt = KI*delta + (KP - d)*omega - P_L(t)

Mass-spring-damper mapping:
    m = M,   c = d - KP (total damping),   k = -KI (spring)

CHANGE THE SETTINGS BELOW AND RE-RUN.
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp
from scipy.signal import square

# ===================== SETTINGS =====================
F_DC = 2.6        # data-centre oscillation frequency [Hz]  <-- try 0.5, 2.6, 6
SHAPE = "sine"    # "sine" or "square" (square = training-style on/off load)
AMP = 0.1         # size of the load swing [pu]

M = 0.125         # inertia
d = 0.125         # load damping
KP = -0.3         # proportional gain (your original -2 is very well damped)
KI = -35          # integral gain

T_ON = 3          # time the data-centre oscillation starts [s]
T_OFF = 10        # time it stops [s]  (set to None to keep it running)
NOISE = 0         # small random load changes [pu] (e.g. 0.005 to add realistic background wobble)
T_END = 14        # simulation length [s]
# ====================================================

# ---- natural frequency and damping of the grid model ----
m, c, k = M, d - KP, -KI
wn = np.sqrt(k / m)                 # natural frequency [rad/s]
zeta = c / (2 * np.sqrt(k * m))     # damping ratio
fn = wn / (2 * np.pi)               # natural frequency [Hz]
print(f"Natural frequency  f_n = {fn:.2f} Hz")
print(f"Damping ratio      zeta = {zeta:.3f}")
print(f"Peak gain (theory) 1/(d-KP) = {1/c:.2f}  at f = {fn:.2f} Hz")

# ---- the data-centre load ----
# random background load changes (new value every 0.05 s), same every run
rng = np.random.default_rng(1)
t_noise = np.arange(0, T_END + 0.05, 0.05)
noise_vals = NOISE * rng.standard_normal(len(t_noise))

def dc_load(t):
    """The data-centre oscillation: zero before T_ON and after T_OFF."""
    on = (t >= T_ON) & ((T_OFF is None) | (t < (T_OFF if T_OFF else 0)))
    phase = 2 * np.pi * F_DC * (t - T_ON)
    wave = square(phase) if SHAPE == "square" else np.sin(phase)
    return np.where(on, AMP * wave, 0.0)

def load(t):
    """Total load deviation = background noise + data-centre oscillation."""
    idx = np.minimum((np.asarray(t) / 0.05).astype(int), len(noise_vals) - 1)
    return noise_vals[idx] + dc_load(t)

# ---- the grid model ----
def grid(t, x):
    delta, omega = x
    domega = (KI * delta + (KP - d) * omega - load(t)) / M
    return [omega, domega]

t = np.linspace(0, T_END, 6000)
sol = solve_ivp(grid, [0, T_END], [0, 0], t_eval=t, max_step=0.002)
omega = sol.y[1]

# steady-state size of the frequency swing (ignore the start-up transient)
t_stop = T_OFF if T_OFF else T_END
steady = (t > t_stop - 3) & (t < t_stop)
omega_amp = (omega[steady].max() - omega[steady].min()) / 2
print(f"Simulated frequency swing = {omega_amp:.4f}  (gain = {omega_amp/AMP:.2f})")

# ---- theory: frequency response |omega / P_L| for any forcing frequency ----
f = np.linspace(0.05, 8, 800)
W = 2 * np.pi * f
gain = W / np.sqrt((k - m * W**2) ** 2 + (c * W) ** 2)

# ---- plots ----
fig, ax = plt.subplots(3, 1, figsize=(9, 9))

ax[0].plot(t, load(t), color="#2a78d6", lw=1)
ax[0].set_title(f"Load: data-centre {SHAPE} at {F_DC} Hz "
                f"(on from {T_ON} s" + (f" to {T_OFF} s)" if T_OFF else ")"))
ax[0].set_xlabel("time [s]"); ax[0].set_ylabel("P_L [pu]")

ax[1].plot(t, omega, color="#eb6834", lw=1)
ax[1].set_title("Grid frequency deviation: before, during and after the data-centre oscillation")
ax[1].set_xlabel("time [s]"); ax[1].set_ylabel("omega")
for a in ax[:2]:
    a.axvspan(T_ON, t_stop, color="#2a78d6", alpha=0.08)
    a.set_xlim(0, T_END)

ax[2].plot(f, gain, color="#52514e", lw=2, label="theory: |omega / P_L|")
ax[2].axvline(fn, color="#9a9992", ls="--", lw=1, label=f"natural frequency {fn:.2f} Hz")
ax[2].plot(F_DC, omega_amp / AMP, "o", color="#eb6834", ms=9,
           label=f"your simulation at {F_DC} Hz")
if SHAPE == "square":
    for h in [3, 5]:  # odd harmonics of a square wave
        ax[2].axvline(h * F_DC, color="#1baf7a", ls=":", lw=1.5)
    ax[2].plot([], [], color="#1baf7a", ls=":", label="square-wave harmonics (3f, 5f)")
ax[2].set_title("Resonance curve: how much the grid amplifies each forcing frequency")
ax[2].set_xlabel("forcing frequency [Hz]"); ax[2].set_ylabel("gain")
ax[2].set_xlim(0, 8)
ax[2].legend()

for a in ax:
    a.grid(alpha=0.3)
fig.tight_layout()
plt.savefig("resonance_demo.png", dpi=150)
plt.show()

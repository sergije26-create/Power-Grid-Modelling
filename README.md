# Power-Grid Stability under AI Data-Centre Loads

AI training workloads draw power in fast, periodic bursts. This project models how that kind of demand, and deliberate cyber-attacks on controllable loads, can drive oscillations, resonance and line overloads in electricity grids.

Personal research project, October 2026 – present.

## What's in this repo

| File | What it does |
|---|---|
| `3bus_withPIcontroldemo.py` | Three-bus swing-equation model with PI frequency control. Sweeps the controller gains K_P and K_I to show their effect on frequency response and damping. |
| `3bus_UnderCyberAttack.py` | Adds a dynamic load-altering attack (D-LAA), where compromised load follows grid frequency, and shows how it can destabilise the system. |
| `3bus_withDataCentreLoad.py` | Drives the model with a periodic AI data-centre load profile to simulate the grid's frequency response. |
| `resonance_demo.py` | Forces the system at a range of frequencies and compares the simulated response with forced damped-oscillator theory. Simulated gain matches theory to within 0.1%. |
| `ieee39_power_flow.py` | Power-flow studies on the IEEE 39-bus network in pandapower. The same 1 GW load causes anything from no overload to 154% line loading depending on where it connects. |

## Methods

- Swing-equation dynamics solved with SciPy ODE solvers
- DC power flow and Kron reduction to eliminate load buses
- Eigenvalue (modal) analysis to find oscillation modes and damping
- AC power flow on the IEEE 39-bus system with pandapower

## How to run

Requires Python 3.9+.

```bash
pip install -r requirements.txt
python resonance_demo.py
```

Each script runs on its own and produces its plots.

## Results

**Placement matters.** A 1000 MW data centre pushes the most loaded line from 73% (no data centre) to anywhere between 73% and 154% of its thermal limit, depending on which bus it connects to. The worst case is IEEE bus 4.

![Data-centre placement on the IEEE 39-bus network](figures/ieee39_datacentre_placement.png)

**Load-altering attacks can destabilise the grid.** Sweeping the attack gain K^L, the three-bus system loses stability at K^L* ≈ 3.8.

![Stability margin against attack gain](figures/eq11_KL_sweep.png)

**Resonance.** A periodic load near the grid's natural frequency (2.66 Hz in the demo) is amplified; the simulated gain matches forced-oscillator theory to within 0.1%.

![Resonance demo](figures/resonance_demo.png)

## References

Model equations, parameters and test networks come from published work. See [REFERENCES.md](REFERENCES.md).

## Author

Jovan Sergije Zizic · MEng Electrical and Electronic Engineering, University of Warwick · [LinkedIn](https://linkedin.com/in/sergije-zizic-969896250)

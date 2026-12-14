# References

Sources used in this project, grouped by the part of the code they support.

## 1. Three-bus model with PI control (`3bus_withPIcontroldemo.py`)

- S. Amini, F. Pasqualetti and H. Mohsenian-Rad, "Dynamic Load Altering Attacks Against Power System Stability: Attack Models and Protection Schemes," *IEEE Transactions on Smart Grid*, vol. 9, no. 4, pp. 2862–2872, 2018. [doi:10.1109/TSG.2016.2622686](https://doi.org/10.1109/TSG.2016.2622686)
  - Swing equation and PI frequency controller: Eqs. (3)–(7).
  - Generator parameters: M = D = 0.125, K_P = −2, K_I = −35.
- Network model (DC power flow, B matrix and its B_GG / B_GL / B_LL blocks): University of Warwick ES97A lecture notes, Lecture 4.
- Load-bus angles eliminated by standard Kron reduction (not spelled out in Amini et al.).

## 2. Cyber-attack model (`3bus_UnderCyberAttack.py`)

- Dynamic load-altering attack (D-LAA), with load driven by frequency feedback: Amini et al. (2018), Eq. (11).
- Background: M. P. Goodridge, S. Lakshminarayana and A. Zocca, "Uncovering Load-Altering Attacks Against N−1 Secure Power Grids: A Rare-Event Sampling Approach," *IEEE Transactions on Power Systems*, vol. 40, no. 2, pp. 1269–1281, 2025. [doi:10.1109/TPWRS.2024.3419725](https://doi.org/10.1109/TPWRS.2024.3419725) · preprint [arXiv:2307.08788](https://arxiv.org/abs/2307.08788)

## 3. AI data-centre load model (`3bus_withDataCentreLoad.py`)

- M.-S. Ko and H. Zhu, "Wide-Area Power System Oscillations from Large-Scale AI Workloads," arXiv preprint, 2025. [arXiv:2508.16457](https://arxiv.org/abs/2508.16457)

## 4. Resonance demonstration (`resonance_demo.py`)

- Single-area swing-equation model with M, D and K_I from Amini et al. (2018). K_P = −0.3 was chosen to lower damping so that resonance is clearly visible.
- Theory: the standard forced mass–spring–damper (driven damped oscillator) result.
- Forced-oscillation context:
  - S. A. N. Sarmadi and V. Venkatasubramanian, "Inter-Area Resonance in Power Systems From Forced Oscillations," *IEEE Transactions on Power Systems*, vol. 31, no. 1, pp. 378–386, 2016. [doi:10.1109/TPWRS.2015.2400133](https://doi.org/10.1109/TPWRS.2015.2400133)
  - J. Seppänen, M. Lehtonen, M. Kuivaniemi and L. Haarla, "Forced Oscillation and Inter-Area Mode Resonance – Effect of the Location of the Oscillation Source," *2022 IEEE PES General Meeting*. [doi:10.1109/PESGM48719.2022.9917223](https://doi.org/10.1109/PESGM48719.2022.9917223)
  - NASPI Forced Oscillation Workshop slides, April 2022.

## 5. IEEE 39-bus power-flow studies (`ieee39_power_flow.py`)

- Tool: L. Thurner et al., "pandapower — An Open-Source Python Tool for Convenient Modeling, Analysis, and Optimization of Electric Power Systems," *IEEE Transactions on Power Systems*, vol. 33, no. 6, pp. 6510–6521, 2018. [doi:10.1109/TPWRS.2018.2829021](https://doi.org/10.1109/TPWRS.2018.2829021)
- Network: T. Athay, R. Podmore and S. Virmani, "A Practical Method for the Direct Analysis of Transient Stability," *IEEE Transactions on Power Apparatus and Systems*, vol. PAS-98, no. 2, pp. 573–584, 1979. [doi:10.1109/TPAS.1979.319407](https://doi.org/10.1109/TPAS.1979.319407) (case data via MATPOWER / pandapower `case39`).

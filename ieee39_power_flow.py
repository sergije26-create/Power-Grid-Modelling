"""
Where in the IEEE 39-bus grid does a 1000 MW data centre cause the most stress?

Connects the data centre at each existing load bus in turn, runs an AC power flow
with pandapower, and records the lowest bus voltage and the most heavily loaded line.
Network: pandapower's case39 (IEEE 39-bus / New England test system).
"""
import matplotlib.pyplot as plt
import pandapower as pp
import pandapower.networks as pn

DC_MW = 1000                 # data-centre demand (MW): a very large campus
DC_PF_Q_RATIO = 0.1          # reactive demand assumed at 10% of real power

# ---------- base case: no data centre ----------
base = pn.case39()
pp.runpp(base)
base_max_loading = base.res_line.loading_percent.max()
print(f"Network: {len(base.bus)} buses, {len(base.line)} lines, {len(base.load)} loads")
print(f"Base case: min voltage {base.res_bus.vm_pu.min():.3f} pu, "
      f"max line loading {base_max_loading:.1f} %")

# ---------- data centre at each load bus ----------
results, failed = [], []
for bus in base.load.bus:
    net = pn.case39()                                   # fresh network each time
    pp.create_load(net, bus=bus, p_mw=DC_MW, q_mvar=DC_PF_Q_RATIO * DC_MW, name="DC")
    try:
        pp.runpp(net)
    except pp.LoadflowNotConverged:
        failed.append(bus)                              # grid cannot supply the load here
        continue
    results.append((bus, net.res_bus.vm_pu.min(), net.res_line.loading_percent.max()))

results.sort(key=lambda r: r[2], reverse=True)          # worst line loading first

print("\nIEEE bus | min voltage (pu) | max line loading (%)")
for bus, v, ld in results:
    print(f"{bus + 1:8d} | {v:16.3f} | {ld:8.1f}")       # pandapower is 0-indexed
if failed:
    print("\nPower flow did not converge with the data centre at IEEE buses:",
          [b + 1 for b in failed])

# ---------- plot ----------
plt.figure(figsize=(10, 4))
plt.bar([str(r[0] + 1) for r in results], [r[2] for r in results])
plt.axhline(100, color="red", linestyle="--", label="100 % thermal limit")
plt.axhline(base_max_loading, color="grey", linestyle=":", label="no data centre")
plt.xlabel(f"Bus where the {DC_MW} MW data centre connects (IEEE numbering)")
plt.ylabel("Most loaded line in network (%)")
plt.title("Where you connect the data centre matters")
plt.legend()
plt.tight_layout()
plt.savefig("ieee39_datacentre_placement.png", dpi=120)
plt.show()

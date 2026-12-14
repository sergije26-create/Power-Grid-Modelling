# Lesson 2: scale up. Where in a 39-bus grid does a 1000 MW data centre hurt most?
# Puts the data centre at each load bus in turn, runs a power flow,
# and records the lowest voltage and the most loaded line in the whole network.

import pandapower as pp
import pandapower.networks as pn

DC_MW = 1000           # size of the data centre (MW) - a very large campus
results = []

base = pn.case39()     # IEEE 39-bus (New England) - ready-made, no building needed
print("Buses:", len(base.bus), " Lines:", len(base.line), " Loads:", len(base.load))

pp.runpp(base)         # base case, no data centre, for comparison
print(f"Base case: min voltage {base.res_bus.vm_pu.min():.3f} pu, "
      f"max line loading {base.res_line.loading_percent.max():.1f} %")

net = pn.case39()
print(net)


# for bus in base.load.bus:              # try every bus that already has a load
#     net = pn.case39()                  # fresh copy each time
#     pp.create_load(net, bus=bus, p_mw=DC_MW, q_mvar=0.1 * DC_MW, name="DC")
#     try:
#         pp.runpp(net)
#     except Exception:
#         results.append((bus, None, None))   # power flow failed = too much for the grid
#         continue
#     v_min = net.res_bus.vm_pu.min()
#     max_line = net.res_line.loading_percent.max()
#     results.append((bus, v_min, max_line))

# # sort: worst (highest line loading) first
# ok = [r for r in results if r[1] is not None]
# ok.sort(key=lambda r: r[2], reverse=True)

# print("\n(Bus numbers start at 0 here; IEEE numbering starts at 1, so add 1.)")
# print("\nBus | min voltage (pu) | max line loading (%)")
# for bus, v, ld in ok:
#     print(f"{bus:3d} | {v:.3f}            | {ld:6.1f}")

# failed = [r[0] for r in results if r[1] is None]
# if failed:
#     print("\nPower flow did not converge with DC at buses:", failed)

# # ---------- Plot: worst line loading for each data-centre location ----------
# import matplotlib.pyplot as plt

# buses = [str(r[0] + 1) for r in ok]     # +1 to show IEEE bus numbers
# loading = [r[2] for r in ok]

# plt.figure(figsize=(10, 4))
# plt.bar(buses, loading)
# plt.axhline(100, color="red", linestyle="--", label="100 % thermal limit")
# plt.axhline(base.res_line.loading_percent.max(), color="grey", linestyle=":",
#             label="no data centre")
# plt.xlabel("Bus where the 1000 MW data centre connects (IEEE numbering)")
# plt.ylabel("Most loaded line in network (%)")
# plt.title("Where you connect the data centre matters")
# plt.legend()
# plt.tight_layout()
# plt.savefig("lesson2_where_to_put_dc.png", dpi=120)
# plt.show()

"""Find the data-centre demand (MW) at IEEE bus 4 that first overloads a line,
then count how often each real UKPN site would exceed it at a given capacity."""
import sys, numpy as np, pandas as pd, pandapower as pp, pandapower.networks as pn
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from pathlib import Path
OUT = Path("outputs"); OUT.mkdir(exist_ok=True)
BUS_IEEE, CAP = 4, 1000.0

net = pn.case39()
dc = pp.create_load(net, bus=BUS_IEEE - 1, p_mw=0.0, q_mvar=0.0, name="Data centre")
rows = []
for p in np.arange(0, 1001, 10):
    net.load.loc[dc, ["p_mw", "q_mvar"]] = [p, 0.1 * p]
    pp.runpp(net, numba=False)
    rows.append((p, net.res_line.loading_percent.max(), net.res_bus.vm_pu.min()))
sw = pd.DataFrame(rows, columns=["p_mw", "max_loading", "min_v"])
sw.to_csv(OUT / "bus4_sweep.csv", index=False)
assert sw.max_loading.is_monotonic_increasing, "loading not monotonic, threshold method invalid"
thr = float(np.interp(100, sw.max_loading, sw.p_mw))
print(f"Line loading reaches 100% at {thr:.0f} MW at bus {BUS_IEEE}")

df = pd.read_parquet(sys.argv[1])
df["t"] = pd.to_datetime(df.utc_timestamp, utc=True)
res = []
for site, g in df.groupby("anonymised_data_centre_name"):
    mw = g.hh_utilisation_ratio * CAP
    over = mw > thr
    yrs = (g.t.max() - g.t.min()).days / 365.25
    res.append(dict(site=site, dc_type=g.dc_type.iloc[0], mean_mw=mw.mean(), peak_mw=mw.max(),
                    half_hours_over=int(over.sum()), hours_over_per_year=over.sum() / 2 / yrs,
                    pct_time_over=100 * over.mean()))
r = pd.DataFrame(res).sort_values("peak_mw", ascending=False)
r.to_csv(OUT / "overload_by_site.csv", index=False)
print(r.round(1).to_string(index=False))

fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(sw.p_mw, sw.max_loading, lw=2)
ax.axhline(100, ls="--", c="k", lw=1); ax.axvline(thr, ls=":", c="grey")
ax.set_xlabel(f"Data-centre demand at IEEE bus {BUS_IEEE} (MW)"); ax.set_ylabel("Highest line loading (%)")
ax.set_title(f"Overload threshold: {thr:.0f} MW"); ax.grid(alpha=.3)
plt.tight_layout(); plt.savefig(OUT / "fig_bus4_threshold.png", dpi=150)

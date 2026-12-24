"""
IEEE 39-bus time-series power flow driven by real data-centre demand profiles.

Instead of connecting a fixed 1 GW load (the snapshot study in ieee39_power_flow.py),
this script scales a real UK Power Networks half-hourly utilisation profile to a chosen
data-centre capacity and runs a power flow for every half-hour, recording how heavily
the network is loaded over time.

Data: UKPN Open Data Portal, "Data Centre Demand Profiles" export
      (columns used: anonymised_data_centre_name, utc_timestamp, hh_utilisation_ratio)

Usage:
    python ieee39_timeseries_dc.py export.csv                      # average of all sites
    python ieee39_timeseries_dc.py export.csv --site "Data Centre #7"
    python ieee39_timeseries_dc.py export.csv --bus 4 --capacity 1000 --start 2025-07-01 --days 7

Assumptions (state these in the README):
    - The profile is a utilisation ratio of maximum import capacity, so
      demand (MW) = utilisation x chosen capacity (MW). Site sizes are anonymised.
    - Reactive power is 10% of real power, as in the snapshot study.
    - The rest of the IEEE 39-bus network is held at its base-case loads and generation.
"""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import pandapower as pp
import pandapower.networks as pn

OUT = Path("outputs")
OUT.mkdir(exist_ok=True)


def load_profile(path, site, start, days):
    p = Path(path)
    df = pd.read_parquet(p) if p.suffix == ".parquet" else pd.read_csv(p, sep=None, engine="python")
    df["utc"] = pd.to_datetime(df["utc_timestamp"], utc=True, errors="coerce")
    df["util"] = pd.to_numeric(df["hh_utilisation_ratio"], errors="coerce")
    df = df.dropna(subset=["utc", "util"])

    if site:
        df = df[df["anonymised_data_centre_name"] == site]
        if df.empty:
            raise SystemExit(f"No rows for site '{site}'")
        prof = df.groupby("utc")["util"].mean()
        label = site
    else:
        prof = df.groupby("utc")["util"].mean()           # average across all sites
        label = "average of all sites"

    t0 = pd.Timestamp(start, tz="UTC") if start else prof.index.min()
    prof = prof[(prof.index >= t0) & (prof.index < t0 + pd.Timedelta(days=days))]
    if prof.empty:
        raise SystemExit("No data in the chosen window; try another --start date")
    return prof.sort_index(), label


def run(profile, bus_ieee, capacity_mw):
    net = pn.case39()
    bus = bus_ieee - 1                                    # pandapower buses are 0-indexed
    dc = pp.create_load(net, bus=bus, p_mw=0.0, q_mvar=0.0, name="Data centre")

    pp.runpp(net)
    base_max = net.res_line.loading_percent.max()

    rows = []
    for t, u in profile.items():
        p = u * capacity_mw
        net.load.at[dc, "p_mw"] = p
        net.load.at[dc, "q_mvar"] = 0.1 * p
        try:
            pp.runpp(net)
            rows.append((t, u, p, net.res_line.loading_percent.max(), net.res_bus.vm_pu.min()))
        except pp.LoadflowNotConverged:
            rows.append((t, u, p, float("nan"), float("nan")))
    res = pd.DataFrame(rows, columns=["utc", "util", "dc_mw", "max_line_loading_pct", "min_voltage_pu"])
    return res.set_index("utc"), base_max


def report(res, base_max, label, bus, cap):
    over = (res["max_line_loading_pct"] > 100).sum() / 2      # half-hours -> hours
    print(f"Profile: {label} | bus {bus} | capacity {cap:.0f} MW | {len(res)} half-hours")
    print(f"Base case (no data centre) max line loading: {base_max:.1f} %")
    print(f"Data-centre demand: mean {res.dc_mw.mean():.0f} MW, peak {res.dc_mw.max():.0f} MW")
    print(f"Max line loading: mean {res.max_line_loading_pct.mean():.1f} %, "
          f"peak {res.max_line_loading_pct.max():.1f} %")
    print(f"Hours with a line above 100 %: {over:.1f}")
    print(f"Lowest bus voltage seen: {res.min_voltage_pu.min():.3f} pu")
    res.to_csv(OUT / "ieee39_timeseries_results.csv")

    fig, ax = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
    ax[0].plot(res.index, res.dc_mw, lw=1)
    ax[0].set_ylabel("Data-centre demand (MW)")
    ax[0].set_title(f"Real data-centre profile ({label}) at IEEE bus {bus}, {cap:.0f} MW capacity", loc="left")
    ax[1].plot(res.index, res.max_line_loading_pct, lw=1)
    ax[1].axhline(100, color="red", ls="--", label="100 % thermal limit")
    ax[1].axhline(base_max, color="grey", ls=":", label="no data centre")
    ax[1].set_ylabel("Most loaded line (%)")
    ax[1].legend(loc="upper right")
    for a in ax:
        a.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUT / "fig_ieee39_timeseries.png", dpi=150)
    print(f"Saved results and figure in {OUT.resolve()}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--site", default=None, help='e.g. "Data Centre #7"; default = average of all sites')
    ap.add_argument("--bus", type=int, default=4, help="IEEE bus number (1-39), default 4 = worst case")
    ap.add_argument("--capacity", type=float, default=1000, help="data-centre capacity in MW")
    ap.add_argument("--start", default=None, help="start date, e.g. 2025-07-01")
    ap.add_argument("--days", type=int, default=7)
    a = ap.parse_args()

    prof, label = load_profile(a.data, a.site, a.start, a.days)
    res, base = run(prof, a.bus, a.capacity)
    report(res, base, label, a.bus, a.capacity)

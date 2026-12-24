"""
UK Power Networks - Data Centre Demand Profiles: exploratory analysis.

Data: UKPN Open Data Portal, dataset "ukpn-data-centre-demand-profiles".
Columns: cleansed_voltage_level, anonymised_data_centre_name, dc_type,
         local_timestamp, utc_timestamp, hh_utilisation_ratio

Usage:
    python ukpn_dc_analysis.py path/to/export.csv      (or .parquet)

Outputs (in ./outputs):
    ukpn_dc.sqlite        - cleaned data in a SQLite table, for SQL queries
    site_summary.csv      - one row per site: mean, peak, load factor, data coverage
    fig_daily_profile.png - average utilisation by hour of day, enterprise vs co-located
    fig_weekly.png        - weekday vs weekend profile
    fig_monthly_trend.png - monthly mean utilisation 2023 onwards, by type
    fig_load_factor.png   - distribution of site load factors
"""
import sqlite3
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

OUT = Path("outputs")
OUT.mkdir(exist_ok=True)

COLS = {
    "cleansed_voltage_level": "voltage",
    "anonymised_data_centre_name": "site",
    "dc_type": "dc_type",
    "utc_timestamp": "utc",
    "hh_utilisation_ratio": "util",
}


# ---------------------------------------------------------------- 1. load and clean
def load(path: str) -> pd.DataFrame:
    p = Path(path)
    if p.suffix == ".parquet":
        df = pd.read_parquet(p)
    else:
        # the portal's CSV export uses ';' as a separator by default
        df = pd.read_csv(p, sep=None, engine="python")
    df = df.rename(columns=COLS)[list(COLS.values())]

    df["utc"] = pd.to_datetime(df["utc"], utc=True, errors="coerce")
    df["util"] = pd.to_numeric(df["util"], errors="coerce")

    n0 = len(df)
    df = df.dropna(subset=["utc", "util"])
    df = df.drop_duplicates(subset=["site", "utc"])
    print(f"Loaded {n0:,} rows; {len(df):,} after removing blanks and duplicates")

    # flag physically odd values rather than silently dropping them
    odd = df[(df["util"] < 0) | (df["util"] > 1.5)]
    print(f"Rows with utilisation < 0 or > 1.5: {len(odd):,} (kept, but check them)")

    df["local"] = df["utc"].dt.tz_convert("Europe/London")
    df["hour"] = df["local"].dt.hour + df["local"].dt.minute / 60
    df["weekend"] = df["local"].dt.dayofweek >= 5
    df["month"] = df["local"].dt.to_period("M").dt.to_timestamp()
    return df.sort_values(["site", "utc"])


# ---------------------------------------------------------------- 2. SQLite copy
def to_sqlite(df: pd.DataFrame) -> None:
    con = sqlite3.connect(OUT / "ukpn_dc.sqlite")
    cols = ["voltage", "site", "dc_type", "utc", "util"]
    out = df[cols].copy()
    out["utc"] = out["utc"].dt.strftime("%Y-%m-%d %H:%M:%S")
    out.to_sql("profiles", con, if_exists="replace", index=False)
    con.execute("CREATE INDEX IF NOT EXISTS idx_site_time ON profiles(site, utc)")

    # example query: mean and peak utilisation per data centre type
    q = """
        SELECT dc_type,
               COUNT(DISTINCT site)  AS sites,
               ROUND(AVG(util), 3)   AS mean_util,
               ROUND(MAX(util), 3)   AS peak_util
        FROM profiles
        GROUP BY dc_type
    """
    print("\nSQL: utilisation by data centre type")
    print(pd.read_sql(q, con).to_string(index=False))
    con.close()


# ---------------------------------------------------------------- 3. per-site summary
def site_summary(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby(["site", "dc_type", "voltage"])["util"]
    s = g.agg(mean_util="mean", peak_util="max", p95_util=lambda x: x.quantile(0.95),
              n_halfhours="count").reset_index()
    # load factor = average demand / peak demand (1.0 = perfectly flat)
    s["load_factor"] = s["mean_util"] / s["peak_util"]
    s.to_csv(OUT / "site_summary.csv", index=False)
    print(f"\nSite summary written for {len(s)} sites")
    print("Median across sites:"); print(s.groupby("dc_type")[["mean_util", "peak_util", "load_factor"]].median().round(3))
    return s


# ---------------------------------------------------------------- 4. figures
def figures(df: pd.DataFrame, summary: pd.DataFrame) -> None:
    # daily profile
    daily = df.groupby(["dc_type", "hour"])["util"].mean().unstack(0)
    ax = daily.plot(figsize=(8, 4))
    ax.set(xlabel="Hour of day (UK local time)", ylabel="Mean utilisation ratio",
           title="Average daily demand profile of data centres")
    ax.grid(alpha=0.3)
    plt.tight_layout(); plt.savefig(OUT / "fig_daily_profile.png", dpi=150); plt.close()

    # weekday vs weekend
    wk = df.groupby(["weekend", "hour"])["util"].mean().unstack(0)
    wk.columns = ["Weekday", "Weekend"]
    ax = wk.plot(figsize=(8, 4))
    ax.set(xlabel="Hour of day", ylabel="Mean utilisation ratio",
           title="Weekday vs weekend demand")
    ax.grid(alpha=0.3)
    plt.tight_layout(); plt.savefig(OUT / "fig_weekly.png", dpi=150); plt.close()

    # monthly trend
    trend = df.groupby(["month", "dc_type"])["util"].mean().unstack(1)
    ax = trend.plot(figsize=(9, 4), marker="o", ms=3)
    ax.set(xlabel="Month", ylabel="Mean utilisation ratio",
           title="Monthly mean utilisation, 2023 onwards")
    ax.grid(alpha=0.3)
    plt.tight_layout(); plt.savefig(OUT / "fig_monthly_trend.png", dpi=150); plt.close()

    # load factor distribution
    ax = summary["load_factor"].plot(kind="hist", bins=20, figsize=(7, 4))
    ax.set(xlabel="Load factor (mean / peak)", ylabel="Number of sites",
           title="How flat is data-centre demand?")
    plt.tight_layout(); plt.savefig(OUT / "fig_load_factor.png", dpi=150); plt.close()
    print(f"\nFigures saved in {OUT.resolve()}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: python ukpn_dc_analysis.py path/to/export.csv")
    data = load(sys.argv[1])
    to_sqlite(data)
    summ = site_summary(data)
    figures(data, summ)

"""The project's check: fails loudly if the ACS arithmetic, the margins of error, the model or the map data break.

    ./venv/bin/python check.py

1. the national share recomputes from the raw US row; income bands add up to all households; counties sum to the US
2. the margin of error for one county matches a hand calculation of the Census Bureau's proportion formula
3. a NumPy weighted-least-squares refit reproduces the full model's coefficients
4. the map data has every county and matches the county table
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

import analysis as A

HERE = Path(__file__).parent
R = HERE / "results"


def main():
    raw = pd.read_csv(A.RAW / "acs5y2024_b28002.dat", sep="|").set_index("GEO_ID")
    us = raw.loc["0100000US"]
    share = (us["B28002_E001"] - us["B28002_E002"]) / us["B28002_E001"]
    s = json.loads((R / "summary.json").read_text())
    assert abs(share - s["national"]["no_subscription"]) < 1e-12

    b4 = pd.read_csv(A.RAW / "acs5y2024_b28004.dat", sep="|").set_index("GEO_ID").loc["0100000US"]
    inc = pd.read_csv(R / "by_income.csv")
    assert inc["households"].sum() == b4["B28004_E001"]
    without = sum(b4[f"B28004_E{5 + 4 * i:03d}"] for i in range(6))
    assert abs((inc["households"] * inc["no_subscription"]).sum() / without - 1) < 1e-3     # shares are stored to 4 decimals

    c = A.county_table()
    cty = c[c.index.str.startswith("0500000US") & ~c.index.str.startswith("0500000US72")]
    assert abs(cty["households"].sum() / c.loc["0100000US", "households"] - 1) < 0.001

    r = raw.loc["0500000US12057"]                                     # Hillsborough County, FL, by hand
    n, n_m = r["B28002_E001"] - r["B28002_E002"], (r["B28002_M001"] ** 2 + r["B28002_M002"] ** 2) ** 0.5
    p = n / r["B28002_E001"]
    hand = (n_m ** 2 - p ** 2 * r["B28002_M001"] ** 2) ** 0.5 / r["B28002_E001"]
    assert abs(hand - c.loc["0500000US12057", "no_subscription_moe"]) < 1e-12

    coef = pd.read_csv(R / "coefficients.csv").query("model == 'all'").set_index("term")["points"]
    rucc = pd.read_csv(A.RAW / "rucc2023.csv", dtype={"FIPS": str}, encoding="latin1").query("Attribute == 'RUCC_2023'").set_index("FIPS")["Value"]
    m = cty.assign(fips=cty.index.str[-5:])
    m = m.assign(rural=pd.to_numeric(rucc.reindex(m["fips"]).values).astype(float)).dropna(subset=["median_income", "rural", "no_subscription"])
    m["rural"] = m["rural"].astype(int).map(A.RURAL)
    z = lambda x: (x - x.mean()) / x.std()
    X = np.column_stack([np.ones(len(m)), z(np.log(m["median_income"])), z(m["age65_share"]), z(m["no_hs_share"]),
                         (m["rural"] == "nonmetro, next to a metro").astype(float), (m["rural"] == "nonmetro, remote").astype(float)])
    sw = np.sqrt(m["households"].values)
    beta = np.linalg.lstsq(X * sw[:, None], 100 * m["no_subscription"].values * sw, rcond=None)[0]
    assert abs(beta[1] - coef["log_income_z"]) < 1e-3 and abs(beta[5] - coef["C(rural, Treatment('metro'))[T.nonmetro, remote]"]) < 1e-3

    md = json.loads((HERE / "explorer" / "map_data.json").read_text())
    assert len(md) == len(cty.dropna(subset=["no_subscription"])) == 3144
    assert abs(md["12057"][2] - round(100 * c.loc["0500000US12057", "no_subscription"], 1)) < 1e-9
    print(f"OK: national {100 * share:.1f}% recomputed; income bands and counties add up; Hillsborough MOE by hand "
          f"(±{100 * hand:.1f} pts); WLS refit matches (income {beta[1]:.2f}, remote rural +{beta[5]:.2f} pts); map has all 3,144 counties")


if __name__ == "__main__":
    main()

"""Step 2: who is still offline in the US, and is it about access (rural infrastructure) or adoption (income, age,
education)?

    ./venv/bin/python analysis.py

Outcome: share of households with no internet subscription (ACS 2020-2024, B28002: total minus "with a subscription").
Every county share carries the ACS margin of error, computed with the Census Bureau's formula for a proportion.
Counties are the 50 states plus DC (Puerto Rico left out: different survey context).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

HERE = Path(__file__).parent
RAW = HERE / "data" / "raw"
RURAL = {1: "metro", 2: "metro", 3: "metro", 4: "nonmetro, next to a metro", 6: "nonmetro, next to a metro",
         8: "nonmetro, next to a metro", 5: "nonmetro, remote", 7: "nonmetro, remote", 9: "nonmetro, remote"}


def read(name):
    d = pd.read_csv(RAW / name, sep="|", dtype={"GEO_ID": str})
    d = d.set_index("GEO_ID").apply(pd.to_numeric, errors="coerce")
    est = [c for c in d.columns if "_E" in c]
    moe = [c for c in d.columns if "_M" in c]
    d[est] = d[est].where(d[est] >= 0)                      # ACS codes missing estimates as large negatives (-666666666)
    d[moe] = d[moe].mask(d[moe] == -555555555, 0)            # -555555555: controlled estimate, no sampling error
    d[moe] = d[moe].where(d[moe] >= 0)
    return d


def prop_moe(num, num_moe, den, den_moe):
    """ACS formula for the margin of error of a proportion (falls back to the ratio formula if the root goes negative)."""
    p = num / den
    inside = num_moe ** 2 - p ** 2 * den_moe ** 2
    ratio = num_moe ** 2 + p ** 2 * den_moe ** 2
    return np.sqrt(np.where(inside < 0, ratio, inside)) / den


def county_table():
    b2, b3, inc = read("acs5y2024_b28002.dat"), read("acs5y2024_b28003.dat"), read("acs5y2024_b19013.dat")
    age, edu = read("acs5y2024_b01001.dat"), read("acs5y2024_b15003.dat")
    c = pd.DataFrame(index=b2.index)
    c["households"] = b2["B28002_E001"]
    no_sub = b2["B28002_E001"] - b2["B28002_E002"]
    no_sub_moe = np.sqrt(b2["B28002_M001"] ** 2 + b2["B28002_M002"] ** 2)          # MOE of a difference
    c["no_subscription"] = no_sub / c["households"]
    c["no_subscription_moe"] = prop_moe(no_sub, no_sub_moe, c["households"], b2["B28002_M001"])
    c["no_access"] = b2["B28002_E013"] / c["households"]
    c["cellular_only"] = b2["B28002_E006"] / c["households"]
    c["no_computer"] = b3["B28003_E006"] / b3["B28003_E001"]
    c["median_income"] = inc["B19013_E001"]
    old = sum(age[f"B01001_E{n:03d}"] for n in list(range(20, 26)) + list(range(44, 50)))
    c["age65_share"] = old / age["B01001_E001"]
    c["no_hs_share"] = sum(edu[f"B15003_E{n:03d}"] for n in range(2, 17)) / edu["B15003_E001"]
    return c


def by_income(b4):
    us = b4.loc["0100000US"]
    bands = ["< $10k", "$10-20k", "$20-35k", "$35-50k", "$50-75k", "$75k+"]
    rows = []
    for i, band in enumerate(bands):
        tot, without = us[f"B28004_E{2 + 4 * i:03d}"], us[f"B28004_E{5 + 4 * i:03d}"]
        rows.append({"income": band, "households": int(tot), "no_subscription": without / tot})
    return pd.DataFrame(rows)


def main():
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    c = county_table()
    us = c.loc["0100000US"]
    states = c[c.index.str.startswith("0400000US")].copy()
    cty = c[c.index.str.startswith("0500000US")].copy()
    cty["fips"] = cty.index.str[-5:]
    cty = cty[~cty["fips"].str.startswith("72")]                                                # drop Puerto Rico
    rucc = pd.read_csv(RAW / "rucc2023.csv", dtype={"FIPS": str}, encoding="latin1")
    rc = rucc[rucc["Attribute"] == "RUCC_2023"].set_index("FIPS")
    cty["county"] = rc["County_Name"].reindex(cty["fips"]).values
    cty["state"] = rc["State"].reindex(cty["fips"]).values
    cty["rucc"] = pd.to_numeric(rc["Value"].reindex(cty["fips"]).values)
    cty["rural"] = cty["rucc"].map(RURAL)
    funnel = {"counties in ACS file (50 states, DC, PR)": int(c.index.str.startswith("0500000US").sum()),
              "without Puerto Rico": int(len(cty)), "matched to a 2023 rural-urban code": int(cty["rucc"].notna().sum()),
              "with all model variables": int(cty[["no_subscription", "median_income", "age65_share", "no_hs_share", "rucc"]].notna().all(axis=1).sum())}
    cty["reliable"] = cty["no_subscription_moe"] <= 0.05

    nat = {"households": int(us["households"]), "no_subscription": float(us["no_subscription"]), "no_access": float(us["no_access"]),
           "cellular_only": float(us["cellular_only"]), "no_computer": float(us["no_computer"]),
           "households_no_subscription": int(round(us["households"] * us["no_subscription"]))}
    trend = []
    for y in (2021, 2022, 2023, 2024):
        b = read(f"acs1y{y}_b28002.dat").loc["0100000US"]
        trend.append({"year": y, "no_subscription": (b["B28002_E001"] - b["B28002_E002"]) / b["B28002_E001"],
                      "cellular_only": b["B28002_E006"] / b["B28002_E001"]})
    trend = pd.DataFrame(trend)
    trend.round(4).to_csv(out / "national_trend_1yr.csv", index=False)
    inc = by_income(read("acs5y2024_b28004.dat"))
    inc.round(4).to_csv(out / "by_income.csv", index=False)

    m = cty.dropna(subset=["no_subscription", "median_income", "age65_share", "no_hs_share", "rural"]).copy()
    m["log_income"] = np.log(m["median_income"])
    z = lambda s: (s - s.mean()) / s.std()
    for col in ["log_income", "age65_share", "no_hs_share"]:
        m[col + "_z"] = z(m[col])
    m["y"] = 100 * m["no_subscription"]
    w = m["households"]
    fits = {
        "rurality only": "y ~ C(rural, Treatment('metro'))",
        "income, age, education only": "y ~ log_income_z + age65_share_z + no_hs_share_z",
        "all": "y ~ log_income_z + age65_share_z + no_hs_share_z + C(rural, Treatment('metro'))",
        "all + state": "y ~ log_income_z + age65_share_z + no_hs_share_z + C(rural, Treatment('metro')) + C(state)",
    }
    models = {k: smf.wls(f, m, weights=w).fit(cov_type="HC3") for k, f in fits.items()}
    coefs = []
    for k in ["rurality only", "all", "all + state"]:
        mm = models[k]
        for term in mm.params.index:
            if term == "Intercept" or term.startswith("C(state"):
                continue
            ci = mm.conf_int().loc[term]
            coefs.append({"model": k, "term": term, "points": mm.params[term], "lo": ci[0], "hi": ci[1], "p": mm.pvalues[term]})
    pd.DataFrame(coefs).round(4).to_csv(out / "coefficients.csv", index=False)
    fit_summary = {k: {"r2": float(v.rsquared), "n": int(v.nobs)} for k, v in models.items()}

    rural = m.groupby("rural").apply(lambda g: pd.Series({"counties": len(g), "households": g["households"].sum(),
                                                          "no_subscription": np.average(g["no_subscription"], weights=g["households"]),
                                                          "median_income": np.average(g["median_income"], weights=g["households"])}))
    rural.round(4).to_csv(out / "by_rurality.csv")
    st = states.assign(state=states.index.str[-2:])
    st = st[st["state"] != "72"][["households", "no_subscription", "no_subscription_moe", "cellular_only", "no_computer", "median_income"]]
    st.round(4).to_csv(out / "states.csv")

    fl = cty[cty["state"] == "FL"].sort_values("no_subscription", ascending=False)
    fl[["county", "households", "no_subscription", "no_subscription_moe", "cellular_only", "median_income", "rural"]].round(4).to_csv(out / "florida.csv", index=False)
    summary = {"funnel": funnel, "national": nat, "fits": fit_summary,
               "counties_reliable_moe_le_5pts": int(cty["reliable"].sum()),
               "county_no_subscription_quantiles": cty["no_subscription"].quantile([0.1, 0.5, 0.9]).round(4).to_dict(),
               "florida": {"households": int(fl["households"].sum()),
                           "no_subscription": float(np.average(fl["no_subscription"], weights=fl["households"]))}}
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=float) + "\n")

    keep = cty.dropna(subset=["no_subscription"])
    mapdata = {r.fips: [r.county, r.state, round(100 * r.no_subscription, 1), round(100 * r.no_subscription_moe, 1),
                        round(100 * r.cellular_only, 1), round(100 * r.no_computer, 1),
                        None if np.isnan(r.median_income) else int(r.median_income), r.rural if isinstance(r.rural, str) else "unknown"]
               for r in keep.itertuples()}
    (HERE / "explorer" / "map_data.json").write_text(json.dumps(mapdata, separators=(",", ":")) + "\n")

    print(json.dumps(summary, indent=1, default=float))
    print(trend.round(4).to_string(index=False))
    print(inc.round(4).to_string(index=False))
    print(rural.round(4).to_string())
    print(pd.DataFrame(coefs).round(3).to_string(index=False))
    print(fl.head(8)[["county", "no_subscription", "no_subscription_moe", "median_income", "rural"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()

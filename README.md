# Who is still offline in America? (digital divide, ACS 2020–2024)

Government services, healthcare, school and job applications have moved online, so a household without internet is
left out of digital transformation. This project measures who is still offline in every US county. It then asks the
question behind states' Digital Equity Plans: **is the gap mainly about access (rural infrastructure) or adoption
(income, age, education)?** The two call for different programmes.

**[Interactive county map](https://mrrishit909.github.io/projects/digital-divide/explorer/)** · Build log: https://mrrishit909.github.io/projects/digital-divide/

## Data (all public, no API key)

- US Census Bureau, American Community Survey 5-year estimates 2020–2024, from the table-based summary files:
  B28002 (internet subscriptions), B28003 (computers), B28004 (internet by income), B19013 (median income),
  B01001 (age), B15003 (education). The Census API now needs a key; the summary files don't.
- ACS 1-year 2021–2024, B28002, for the national trend.
- USDA Economic Research Service, 2023 Rural-Urban Continuum Codes.

"No internet subscription" means total households minus those with a subscription (B28002). It includes the 6.5% with no
access at all and those who can get online without paying, for example at a library.

## Steps

| Step | File | What it does |
|---|---|---|
| 1 | `download.py` | streams the national files, keeping US, state and county rows |
| 2 | `analysis.py` | shares with margins of error, trend, income gap, access-vs-adoption regression, Florida, map data |
| 3 | `charts.py`, `explorer/` | charts and an interactive county map (vendored D3, no CDN) |
| 4 | `check.py` | national figure from the raw row; sums add up; one margin of error by hand; NumPy refit; map complete |

**Margins of error.** ACS county figures are survey estimates. Each county's share carries its 90% margin of error,
computed with the Census Bureau's formula for a proportion. Only 1,892 of 3,144 counties are within ±5 points, so the
map's ranking list uses only those by default. Placeholder values in the files (−666666666 for a missing estimate,
−555555555 for "no sampling error") are cleaned before use. One county, De Baca, NM, has no published income.

## Findings

**Nationally:**
- **8.9% of households** (11.5 million) have no internet subscription;
- 4.5% have no computer;
- 11.5% rely on a phone data plan alone.

The one-year estimates show the gap closing, from 9.7% in 2021 to 6.7% in 2024. Phone-only households rose over the
same years, from 10.9% to 12.6%.

**Income is the steepest gradient:**

| Household income | No subscription |
|---|---:|
| Under $10k | 22.1% |
| $10–20k | **26.8%** |
| $20–35k | 18.6% |
| $35–50k | 11.9% |
| $50–75k | 7.9% |
| $75k+ | **3.4%** |

**Access vs adoption (3,143 counties, weighted by households, robust errors):**

| County type | Counties | Households offline |
|---|---:|---:|
| Metro | 1,186 | 8.0% |
| Nonmetro, next to a metro | 1,046 | 14.0% |
| Nonmetro, remote | 911 | 14.1% |

- Rural counties have about **6 points** more households offline. Holding income, age and education equal, that
  shrinks to **2.6–2.8 points**, and to 2.3–2.5 within the same state. So most of the rural gap is adoption factors,
  and under half is rurality itself.
- Rurality alone explains 30% of the variation across counties; income, age and education explain 62%.
- One standard deviation higher median income goes with 2.2 points fewer households offline. Older and less-educated
  populations add about half a point each.

**Where it's worst** (counties with margins within ±5 points):
- Washington County, MS (49.7%);
- Navajo Nation counties: Apache, AZ (39.6%), McKinley, NM (35.2%), and the San Juan counties of UT and NM;
- Holmes, OH (36.1%) and LaGrange, IN (32.8%), home to large Amish communities, where being offline is often a choice
  rather than a gap.

The county median is 12.7%; the middle 80% of counties fall between 7.1% and 20.9%.

**Florida:** 8.3% of 8.75 million households. The least-connected counties are small and mostly nonmetro: Jefferson
24.2% (±6.3), Dixie 23.5% (±9.0), Madison 22.8% (±5.8).

**What it implies:** infrastructure money (such as the federal broadband programme) reaches the access part of the
gap. The larger, adoption part needs affordability help, devices and digital-skills training, especially for
low-income households.

## Not done

- County-level associations, not causes; individuals' reasons (cost, no interest, privacy) aren't in this data.
- No broadband-availability (FCC) data. Comparing where service exists with where people subscribe would separate
  access from adoption directly.
- The map's boundaries are from 2017 (us-atlas), so Connecticut's nine planning regions and two newer Alaska census
  areas are blank. They're still in every table.

## Run it

```
python3 -m venv venv && ./venv/bin/pip install pandas numpy statsmodels matplotlib scipy
./venv/bin/python download.py && ./venv/bin/python analysis.py && ./venv/bin/python charts.py && ./venv/bin/python check.py
cd explorer && python3 -m http.server   # then open http://localhost:8000
```

"""Step 1: American Community Survey tables on internet and computers, plus rurality codes.

    ./venv/bin/python download.py

Sources (no API key needed):
  - US Census Bureau, ACS 5-year 2020-2024 table-based summary files (counties, states, US):
    B28002 internet subscriptions, B28003 computers, B28004 internet by household income, B19013 median income,
    B01001 age, B15003 education
  - ACS 1-year 2021-2024, B28002 (US and states), for the trend
  - USDA ERS 2023 Rural-Urban Continuum Codes
Each national file is streamed and only US, state and county rows are kept, into data/raw/ (not committed).
"""
import ssl
import urllib.request
from pathlib import Path

RAW = Path(__file__).parent / "data" / "raw"
SF = "https://www2.census.gov/programs-surveys/acs/summary_file/{y}/table-based-SF/data/{k}YRData/acsdt{k}y{y}-{t}.dat"
KEEP = ("GEO_ID", "0100000US", "0400000US", "0500000US")
RUCC = "https://www.ers.usda.gov/media/5768/2023-rural-urban-continuum-codes.csv?v=27068"
CTX = ssl.create_default_context(cafile="/etc/ssl/cert.pem")


def fetch_table(year, k, table):
    out = RAW / f"acs{k}y{year}_{table}.dat"
    with urllib.request.urlopen(SF.format(y=year, k=k, t=table), context=CTX, timeout=600) as r, out.open("w") as f:
        for line in r:
            line = line.decode("utf-8")
            if line.startswith(KEEP):
                f.write(line)
    print(out.name, sum(1 for _ in out.open()) - 1, "rows")


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    for t in ["b28002", "b28003", "b28004", "b19013", "b01001", "b15003"]:
        fetch_table(2024, 5, t)
    for y in (2021, 2022, 2023, 2024):
        fetch_table(y, 1, "b28002")
    req = urllib.request.Request(RUCC, headers={"User-Agent": "Mozilla/5.0"})
    (RAW / "rucc2023.csv").write_bytes(urllib.request.urlopen(req, context=CTX, timeout=120).read())
    print("rucc2023.csv", (RAW / "rucc2023.csv").stat().st_size, "bytes")

"""Recompute pole-to-win for one decade from raw Bronze CSVs."""
import csv, sys
from pathlib import Path

bronze, decade = Path(sys.argv[1]), int(sys.argv[2])
with (bronze / "races.csv").open(newline="", encoding="utf-8") as f:
    year = {r["raceId"]: int(r["year"]) for r in csv.DictReader(f)}
pole, won = set(), set()
with (bronze / "results.csv").open(newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        if r["grid"] == "1":
            pole.add(r["raceId"])
            if r["position"] == "1":
                won.add(r["raceId"])
eligible = {r for r in pole if decade <= year[r] < decade + 10 and year[r] <= 2024}
print(f"{decade}s: eligible_races={len(eligible)} pole_wins={len(won & eligible)}")

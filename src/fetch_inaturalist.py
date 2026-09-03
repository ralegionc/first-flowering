"""
Fetch flowering-annotated observations from the iNaturalist API.

Run this on a machine with internet access (the analysis container this repo was
built in is network-restricted, so the shipped real-data numbers come from the
labelled stand-in file; swap in a real download and every downstream step is
identical).

  python src/fetch_inaturalist.py --taxon-id 47602 --place-id 1 \
      --year-min 1990 --out data/records.csv

Annotation used: Plant Phenology (term_id=12) = Flowering (term_value_id=13).
That annotation is what makes this a phenology record rather than a presence
record, and it is the reason the usable history is much shorter than the raw
record history -- annotations are recent even when observations are not.

Useful taxon ids: 47602 Prunus, 47125 Angiospermae, 48796 Taraxacum officinale.
Find others at https://www.inaturalist.org/taxa
"""

from __future__ import annotations

import argparse
import csv
import json
import time
import urllib.parse
import urllib.request

API = "https://api.inaturalist.org/v1/observations"
PER_PAGE = 200


def fetch(params: dict) -> dict:
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "first-flowering-effort-study/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--taxon-id", type=int, required=True)
    ap.add_argument("--place-id", type=int, default=None)
    ap.add_argument("--year-min", type=int, default=1980)
    ap.add_argument("--year-max", type=int, default=None)
    ap.add_argument("--quality", default="research", choices=["research", "any"])
    ap.add_argument("--max-records", type=int, default=200_000)
    ap.add_argument("--out", default="data/records.csv")
    a = ap.parse_args()

    base = {
        "taxon_id": a.taxon_id,
        "term_id": 12,          # Plant Phenology
        "term_value_id": 13,    # Flowering
        "per_page": PER_PAGE,
        "order_by": "id",
        "order": "asc",
        "d1": f"{a.year_min}-01-01",
    }
    if a.place_id:
        base["place_id"] = a.place_id
    if a.year_max:
        base["d2"] = f"{a.year_max}-12-31"
    if a.quality == "research":
        base["quality_grade"] = "research"

    rows, id_above, n = [], 0, 0
    while n < a.max_records:
        params = dict(base, id_above=id_above)
        data = fetch(params)
        results = data.get("results", [])
        if not results:
            break
        for o in results:
            rows.append(
                {
                    "id": o.get("id"),
                    "observed_on": o.get("observed_on"),
                    "scientific_name": (o.get("taxon") or {}).get("name"),
                    "latitude": (o.get("geojson") or {}).get("coordinates", [None, None])[1],
                    "longitude": (o.get("geojson") or {}).get("coordinates", [None, None])[0],
                    "quality_grade": o.get("quality_grade"),
                }
            )
        id_above = results[-1]["id"]
        n += len(results)
        print(f"  fetched {n:,}", end="\r", flush=True)
        time.sleep(1.0)  # be polite; iNat asks for <=1 req/sec sustained

    if not rows:
        raise SystemExit(
            "\nno records returned. Most taxon/place combinations have no "
            "Plant-Phenology=Flowering annotations -- widen the taxon (e.g. a genus "
            "rather than a species), drop --place-id, or relax --quality to 'any'."
        )
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nwrote {len(rows):,} records to {a.out}")


if __name__ == "__main__":
    main()

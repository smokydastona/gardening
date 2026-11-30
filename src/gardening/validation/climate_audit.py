"""Station-level climate statistics computed from retrieved ECCC daily observations.

Everything here is computed from raw bodies stored under research_evidence/relay/.
Statistics describe the weather STATION, never Errington itself. No value is
interpolated, imputed or adjusted, and years with insufficient coverage are excluded.
"""

from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from statistics import mean

RELAY = Path("research_evidence/relay")
OUT_DIR = Path("reports/climate_audit")

# Gazetteer coordinates (BC Geographical Names Web Service, retrieved via the relay).
ERRINGTON = (49.2889, -124.3694)
PLACES = {
    "Errington": ERRINGTON,
    "Parksville": (49.3181, -124.3114),
    "Qualicum Beach": (49.3481, -124.4439),
    "Nanaimo": (49.1639, -123.9381),
    "Port Alberni": (49.2344, -124.8058),
}

STATIONS_ANALYSED = {
    "1026562": "QUALICUM BEACH AIRPORT",
    "1024638": "LITTLE QUALICUM HATCHERY",
    "10253G0": "NANAIMO CITY YARD",
    "1025365": "NANAIMO A",
    "1025369": "NANAIMO A (interim record)",
    "1025370": "NANAIMO A (earlier record)",
    "1036B06": "PORT ALBERNI (AUT)",
    "1030230": "ALBERNI ROBERTSON CREEK",
}
THRESHOLDS_C = (0.0, -2.0, -4.0)
MIN_COVERAGE = 0.90
MIN_COVERAGE_TOTALS = 0.97
MIN_COVERAGE_YEAR = 0.95
SPRING_DATES = ((4, 1), (4, 15), (5, 1), (5, 15))
AUTUMN_DATES = ((9, 30), (10, 15), (11, 1), (11, 15))
LOW_N = 10
REFERENCE_YEAR = 2001  # non-leap year used only to label day-of-year values


def haversine_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 6371.0088 * 2 * math.asin(math.sqrt(h))


def _relay_results(relay: Path):
    for index_path in sorted(relay.glob("*/index.json")):
        index = json.loads(index_path.read_text(encoding="utf-8"))
        for result in index.get("results", []):
            if result.get("fetch_status") == "OK" and result.get("body_file"):
                yield index_path.parent, index, result


def load_daily(relay: Path = RELAY) -> tuple[dict[str, dict[date, dict]], dict[str, str]]:
    """Return {climate_id: {date: properties}} plus source request ids per station."""
    daily: dict[str, dict[date, dict]] = defaultdict(dict)
    sources: dict[str, set[str]] = defaultdict(set)
    for folder, _index, result in _relay_results(relay):
        if "collections/climate-daily/items" not in result["url"]:
            continue
        body = json.loads((folder / result["body_file"]).read_text(encoding="utf-8"))
        for feature in body.get("features", []):
            props = feature["properties"]
            day = datetime.strptime(props["LOCAL_DATE"][:10], "%Y-%m-%d").date()
            daily[props["CLIMATE_IDENTIFIER"]][day] = props
            sources[props["CLIMATE_IDENTIFIER"]].add(folder.name)
    return daily, {k: ", ".join(sorted(v)) for k, v in sources.items()}


def load_stations(relay: Path = RELAY) -> dict[str, dict]:
    stations: dict[str, dict] = {}
    for folder, _index, result in _relay_results(relay):
        if "collections/climate-stations/items" not in result["url"]:
            continue
        body = json.loads((folder / result["body_file"]).read_text(encoding="utf-8"))
        for feature in body.get("features", []):
            props = dict(feature["properties"])
            lon, lat = feature["geometry"]["coordinates"][:2]
            props["lat"], props["lon"] = lat, lon
            props["source_request"] = folder.name
            stations[(props["CLIMATE_IDENTIFIER"], props["STN_ID"])] = props
    return {f"{k[0]}|{k[1]}": v for k, v in stations.items()}


def retrieval_date(relay: Path = RELAY) -> date:
    stamps = [
        index["generated_at_utc"][:10]
        for _f, index, _r in _relay_results(relay)
        if index.get("generated_at_utc")
    ]
    return datetime.strptime(max(stamps), "%Y-%m-%d").date()


def _coverage(days: dict[date, dict], field: str, start: date, end: date) -> tuple[int, int]:
    total = (end - start).days + 1
    have = sum(1 for d, p in days.items() if start <= d <= end and p.get(field) is not None)
    return have, total


def nearest_rank(values: list[float], pct: float) -> float:
    ordered = sorted(values)
    return ordered[max(0, math.ceil(pct * len(ordered)) - 1)]


def _label(doy: float) -> str:
    return date.fromordinal(date(REFERENCE_YEAR, 1, 1).toordinal() + int(doy) - 1).strftime("%b %d")


def _doy(day: date) -> int:
    return (
        (day - date(day.year, 1, 1)).days
        + 1
        - (1 if day.year % 4 == 0 and day > date(day.year, 2, 28) else 0)
    )


def frost_years(days: dict[date, dict], threshold: float) -> dict[int, dict]:
    """Per-year last spring / first autumn frost, only for years with adequate coverage."""
    years = sorted({d.year for d in days})
    out: dict[int, dict] = {}
    for year in years:
        spring_have, spring_total = _coverage(
            days, "MIN_TEMPERATURE", date(year, 1, 1), date(year, 7, 31)
        )
        autumn_have, autumn_total = _coverage(
            days, "MIN_TEMPERATURE", date(year, 8, 1), date(year, 12, 31)
        )
        row: dict = {}
        if spring_have / spring_total >= MIN_COVERAGE:
            cold = [
                d
                for d, p in days.items()
                if date(year, 1, 1) <= d <= date(year, 7, 31)
                and p.get("MIN_TEMPERATURE") is not None
                and p["MIN_TEMPERATURE"] <= threshold
            ]
            row["last_spring"] = _doy(max(cold)) if cold else 0
        if autumn_have / autumn_total >= MIN_COVERAGE:
            cold = [
                d
                for d, p in days.items()
                if date(year, 8, 1) <= d <= date(year, 12, 31)
                and p.get("MIN_TEMPERATURE") is not None
                and p["MIN_TEMPERATURE"] <= threshold
            ]
            row["first_autumn"] = _doy(min(cold)) if cold else 366
        if (
            "last_spring" in row
            and "first_autumn" in row
            and row["last_spring"] > 0
            and row["first_autumn"] < 366
        ):
            row["free_days"] = row["first_autumn"] - row["last_spring"] - 1
        if row:
            out[year] = row
    return out


def frost_rows(station: str, name: str, days: dict[date, dict]) -> list[dict]:
    rows: list[dict] = []
    first_year = min(d.year for d in days)
    last_year = max(d.year for d in days)
    windows = {"all_available": (first_year, last_year), "2011_onward": (2011, last_year)}
    for threshold in THRESHOLDS_C:
        per_year = frost_years(days, threshold)
        for window, (lo, hi) in windows.items():
            selected = {y: r for y, r in per_year.items() if lo <= y <= hi}

            def add(metric: str, value, n: int, note: str = "") -> None:
                rows.append(
                    {
                        "station_name": name,
                        "climate_id": station,
                        "threshold_c": threshold,
                        "window": window,
                        "metric": metric,
                        "value": value,
                        "n_years": n,
                        "low_sample_warning": "YES" if n < LOW_N else "no",
                        "note": note,
                    }
                )

            spring = {y: r["last_spring"] for y, r in selected.items() if "last_spring" in r}
            autumn = {y: r["first_autumn"] for y, r in selected.items() if "first_autumn" in r}
            free = {y: r["free_days"] for y, r in selected.items() if "free_days" in r}
            for label, series, fmt in (
                ("last_spring_frost", spring, "date"),
                ("first_autumn_frost", autumn, "date"),
                ("frost_free_days", free, "days"),
            ):
                if not series:
                    add(f"{label}_p50", "NOT_AVAILABLE", 0, "no year met the coverage rule")
                    continue
                for pct in (0.10, 0.50, 0.90):
                    v = nearest_rank(list(series.values()), pct)
                    shown = _label(v) if fmt == "date" and 0 < v < 366 else v
                    note = (
                        ""
                        if fmt == "days" or 0 < v < 366
                        else "no frost in window for the percentile year"
                    )
                    add(f"{label}_p{int(pct * 100)}", shown, len(series), note)
                add(
                    f"{label}_years",
                    ";".join(str(y) for y in sorted(series)),
                    len(series),
                    "years used",
                )
            for month, day in SPRING_DATES:
                if spring:
                    cutoff = _doy(date(REFERENCE_YEAR, month, day))
                    hits = sum(1 for v in spring.values() if v >= cutoff)
                    add(
                        f"p_frost_on_or_after_{month:02d}-{day:02d}",
                        round(hits / len(spring), 3),
                        len(spring),
                        "empirical share of years",
                    )
            for month, day in AUTUMN_DATES:
                if autumn:
                    cutoff = _doy(date(REFERENCE_YEAR, month, day))
                    hits = sum(1 for v in autumn.values() if v <= cutoff)
                    add(
                        f"p_frost_on_or_before_{month:02d}-{day:02d}",
                        round(hits / len(autumn), 3),
                        len(autumn),
                        "empirical share of years",
                    )
    return rows


def climate_summary(station: str, name: str, days: dict[date, dict]) -> list[dict]:
    rows = []
    for year in sorted({d.year for d in days}):
        start, end = date(year, 1, 1), date(year, 12, 31)
        in_year = {d: p for d, p in days.items() if d.year == year}
        p_have, p_total = _coverage(days, "TOTAL_PRECIPITATION", start, end)
        t_have, t_total = _coverage(days, "MEAN_TEMPERATURE", start, end)
        tn_have, tn_total = _coverage(days, "MIN_TEMPERATURE", start, end)
        tx_have, tx_total = _coverage(days, "MAX_TEMPERATURE", start, end)
        complete_p = p_have / p_total >= MIN_COVERAGE_TOTALS
        complete_t = t_have / t_total >= MIN_COVERAGE_TOTALS

        summer = [
            p["TOTAL_PRECIPITATION"]
            for d, p in in_year.items()
            if d.month in (6, 7, 8) and p.get("TOTAL_PRECIPITATION") is not None
        ]
        summer_days = 92
        mins = [
            p["MIN_TEMPERATURE"] for p in in_year.values() if p.get("MIN_TEMPERATURE") is not None
        ]
        maxs = [
            p["MAX_TEMPERATURE"] for p in in_year.values() if p.get("MAX_TEMPERATURE") is not None
        ]
        rows.append(
            {
                "station_name": name,
                "climate_id": station,
                "year": year,
                "precip_coverage": round(p_have / p_total, 3),
                "annual_precip_mm": round(
                    sum(
                        p["TOTAL_PRECIPITATION"]
                        for p in in_year.values()
                        if p.get("TOTAL_PRECIPITATION") is not None
                    ),
                    1,
                )
                if complete_p
                else "",
                "summer_jja_precip_mm": round(sum(summer), 1)
                if len(summer) / summer_days >= MIN_COVERAGE_TOTALS
                else "",
                "mean_temp_coverage": round(t_have / t_total, 3),
                "mean_annual_temp_c": round(
                    mean(
                        p["MEAN_TEMPERATURE"]
                        for p in in_year.values()
                        if p.get("MEAN_TEMPERATURE") is not None
                    ),
                    2,
                )
                if complete_t
                else "",
                "gdd_base5": round(
                    sum(
                        max(0.0, p["MEAN_TEMPERATURE"] - 5.0)
                        for p in in_year.values()
                        if p.get("MEAN_TEMPERATURE") is not None
                    ),
                    0,
                )
                if complete_t
                else "",
                "min_temp_coverage": round(tn_have / tn_total, 3),
                "lowest_tmin_c": min(mins) if tn_have / tn_total >= MIN_COVERAGE_YEAR else "",
                "max_temp_coverage": round(tx_have / tx_total, 3),
                "highest_tmax_c": max(maxs) if tx_have / tx_total >= MIN_COVERAGE_YEAR else "",
            }
        )
    return rows


def station_inventory(
    stations: dict[str, dict], daily: dict[str, dict[date, dict]], as_of: date
) -> list[dict]:
    rows = []
    for _key, s in sorted(
        stations.items(), key=lambda kv: haversine_km(ERRINGTON, (kv[1]["lat"], kv[1]["lon"]))
    ):
        last = (s.get("DLY_LAST_DATE") or "")[:10]
        current = bool(last) and (as_of - datetime.strptime(last, "%Y-%m-%d").date()).days <= 365
        days = daily.get(s["CLIMATE_IDENTIFIER"], {})
        have = sum(1 for p in days.values() if p.get("MIN_TEMPERATURE") is not None)
        row = {
            "station_name": s["STATION_NAME"],
            "climate_id": s["CLIMATE_IDENTIFIER"],
            "stn_id": s["STN_ID"],
            "latitude": round(s["lat"], 5),
            "longitude": round(s["lon"], 5),
            "elevation_m": s.get("ELEVATION"),
            "distance_from_errington_km": round(haversine_km(ERRINGTON, (s["lat"], s["lon"])), 1),
            "daily_first_date": (s.get("DLY_FIRST_DATE") or "")[:10],
            "daily_last_date": last,
            "operating_at_retrieval": "YES" if current else "no",
            "has_1981_2010_normals_flag": s.get("HAS_NORMALS_DATA"),
            "normal_code": s.get("NORMAL_CODE") or "",
            "daily_records_retrieved": len(days),
            "daily_tmin_values_retrieved": have,
            "analysed_here": "YES"
            if s["CLIMATE_IDENTIFIER"] in STATIONS_ANALYSED and days
            else "no",
            "metadata_source_request": s["source_request"],
        }
        rows.append(row)
    return rows


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=list(rows[0]) if rows else [], lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)


def build(root: Path = Path(".")) -> dict:
    relay = root / RELAY
    daily, sources = load_daily(relay)
    stations = load_stations(relay)
    as_of = retrieval_date(relay)
    frost: list[dict] = []
    summary: list[dict] = []
    for cid, name in STATIONS_ANALYSED.items():
        if cid in daily:
            frost += frost_rows(cid, name, daily[cid])
            summary += climate_summary(cid, name, daily[cid])
    inventory = station_inventory(stations, daily, as_of)
    write_csv(root / "reports/VANCOUVER_ISLAND_CLIMATE_STATIONS.csv", inventory)
    write_csv(root / "reports/ERRINGTON_FROST_STATISTICS.csv", frost)
    write_csv(root / OUT_DIR / "STATION_ANNUAL_SUMMARY.csv", summary)
    return {
        "stations": len(inventory),
        "frost_rows": len(frost),
        "summary_rows": len(summary),
        "as_of": as_of.isoformat(),
        "sources": sources,
    }

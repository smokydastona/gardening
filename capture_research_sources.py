#!/usr/bin/env python3
"""Capture bounded source snapshots for manual horticultural evidence review."""

import datetime
import hashlib
import json
import urllib.error
import urllib.request
from pathlib import Path


SOURCES = {
    "canadian-hardiness": "https://open.canada.ca/data/en/dataset/adda404d-93e4-48e9-b6bf-5d1d3952ff22",
    "nrcan-hardiness": "https://planthardiness.gc.ca/?m=1&lang=en",
    "plantmaps-bc": "https://www.plantmaps.com/en/ca/c/hz/province/british-columbia/plant-hardiness-zones",
    "bc-vegetable-planting": "https://agripure.org/articles/when-to-plant-vegetables-in-bc",
    "vancouver-island-growing": "https://islandparadise.ca/gardening-growing-food-vancouver-island",
    "oregon-vegetable-planting": "https://extension.oregonstate.edu/gardening/techniques/planting-vegetable-garden",
    "wsu-garden-handbook": "https://extension.wsu.edu/pnw-gardeners-handbook/chapter-7-vegetable-gardening/",
    "nanaimo-climate-normals": (
        "https://climate.weather.gc.ca/climate_normals/results_1981_2010_e.html?"
        "searchType=stnName&txtStationName=Nanaimo&searchMethod=contains"
        "&txtCentralLatMin=0&txtCentralLatSec=0&txtCentralLongMin=0"
        "&txtCentralLongSec=0&climate_id=1025370&dispBack=0"
    ),
}
MAX_BYTES = 5 * 1024 * 1024
OUTPUT = Path("build/research-snapshots")


def main() -> int:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    results = []
    for source_id, url in SOURCES.items():
        result = {"source_id": source_id, "url": url}
        request = urllib.request.Request(
            url, headers={"User-Agent": "ErringtonEncyclopediaSourceCheck/1.0"}
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    raise ValueError(f"Source exceeds the {MAX_BYTES}-byte limit")
                filename = f"{source_id}.html"
                (OUTPUT / filename).write_bytes(body)
                result.update(
                    status="captured",
                    final_url=response.geturl(),
                    http_status=response.status,
                    content_type=response.headers.get_content_type(),
                    accessed_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    sha256=hashlib.sha256(body).hexdigest(),
                    snapshot=filename,
                )
        except (urllib.error.URLError, OSError, ValueError) as error:
            result.update(status="error", error=str(error))
        results.append(result)
        print(f"{source_id}: {result['status']}")
    report = {
        "note": "Snapshots are research inputs, not verified claims or reuse permission.",
        "results": results,
    }
    (OUTPUT / "manifest.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return int(any(result["status"] != "captured" for result in results))


if __name__ == "__main__":
    raise SystemExit(main())

"""Sample remote GeoTIFF rasters at geographic points (runs on the relay runner).

Reads only the pixels it needs over HTTP range requests. Records the raw pixel
values, a surrounding window, and the raster's own metadata. It does NOT decode
pixel values into zone names: that needs a legend taken from the data provider.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def head(url: str) -> dict:
    request = urllib.request.Request(
        url, method="HEAD", headers={"User-Agent": "gardening-research-relay/1.0"}
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            keep = {"content-length", "last-modified", "etag", "content-type"}
            return {
                "http_status": response.status,
                **{k.lower(): v for k, v in response.headers.items() if k.lower() in keep},
            }
    except Exception as error:  # recorded, not hidden
        return {"error": f"{type(error).__name__}: {error}"}


def sample(url: str, points: dict[str, list[float]], window: int) -> dict:
    import rasterio
    from pyproj import Transformer
    from rasterio.windows import Window

    record: dict = {
        "url": url,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "headers": head(url),
    }
    with rasterio.Env(
        GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif"
    ):
        with rasterio.open("/vsicurl/" + url) as dataset:
            record["raster"] = {
                "crs": str(dataset.crs),
                "width": dataset.width,
                "height": dataset.height,
                "count": dataset.count,
                "dtype": dataset.dtypes[0],
                "nodata": dataset.nodata,
                "resolution": list(dataset.res),
                "bounds": list(dataset.bounds),
                "tags": dataset.tags(),
                "band_tags": dataset.tags(1),
                "band_description": dataset.descriptions[0],
            }
            try:
                record["raster"]["colormap"] = {
                    str(k): list(v) for k, v in dataset.colormap(1).items() if k < 64
                }
            except ValueError:
                record["raster"]["colormap"] = None
            transformer = Transformer.from_crs("EPSG:4326", dataset.crs, always_xy=True)
            record["points"] = {}
            half = window // 2
            for name, (lon, lat) in points.items():
                x, y = transformer.transform(lon, lat)
                row, col = dataset.index(x, y)
                block = dataset.read(
                    1,
                    window=Window(col - half, row - half, window, window),
                    boundless=True,
                    fill_value=-1,
                )
                record["points"][name] = {
                    "lon": lon,
                    "lat": lat,
                    "x": x,
                    "y": y,
                    "row": row,
                    "col": col,
                    "centre_value": int(block[half, half]),
                    "window": window,
                    "window_values": block.tolist(),
                }
    return record


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--urls-file", type=Path, required=True)
    parser.add_argument("--points-json", required=True, help='{"name": [lon, lat], ...}')
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--window", type=int, default=5)
    args = parser.parse_args()
    points = json.loads(args.points_json)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    samples = []
    for url in [
        line.strip()
        for line in args.urls_file.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]:
        if not url.startswith("https://"):
            samples.append({"url": url, "error": "only https URLs are sampled"})
            continue
        try:
            samples.append(sample(url, points, args.window))
        except Exception as error:  # failures stay visible in the record
            samples.append({"url": url, "error": f"{type(error).__name__}: {error}"})
    index = {
        "job": "hardiness-sample",
        "note": "Raw pixel values only. A successful read is not verification and pixel values are not decoded into zones here.",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "samples": samples,
    }
    (args.output_dir / "index.json").write_text(
        json.dumps(index, indent=2) + "\n", encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

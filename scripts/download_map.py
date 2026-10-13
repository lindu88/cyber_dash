"""Install a small offline Albuquerque vector map, without bulk tile downloads."""
import argparse
import datetime
import gzip
import hashlib
import json
import os
from pathlib import Path
import tempfile
import requests

ROOT = Path(__file__).resolve().parents[1]
BOUNDS = [-106.86, 34.94, -106.44, 35.26]
ARCHIVE_COMMIT = "3dd047e61f079e856ddd8e802983fb8cb5652a09"
ARCHIVE_URL = "https://raw.githubusercontent.com/PacktPublishing/Mastering-Geospatial-Development-with-QGIS-3.x/" + ARCHIVE_COMMIT + "/Chapter06/Streets."
CHECKSUMS = {
    "shp": "b465e0b6d3aec3594fd82582461e903d8dc54ca5c7bcf5ef3728e42d7bca631b",
    "shx": "2aa70a3ab25f7f1e4e5ea44c4e23a6b375f71027fb3e8149811e8d9d4c845cc4",
    "dbf": "f751b24b2c92e480220f34d19a1cefc412796b132cf061169098473c0e75f40a",
    "prj": "678f99f0954640da8cf107d3102d0bc2b10f4ea3f2d1aad786f4df5af338ca77"}
QUERY = '''[out:json][timeout:180];
(
  way["highway"~"^(motorway|trunk|primary|secondary|tertiary|residential|unclassified|motorway_link|trunk_link|primary_link|secondary_link)$"](34.94,-106.86,35.26,-106.44);
  way["waterway"="river"](34.94,-106.86,35.26,-106.44);
  way["natural"="water"](34.94,-106.86,35.26,-106.44);
  way["leisure"="park"](34.94,-106.86,35.26,-106.44);
);out geom;'''


def make_extract(raw: dict) -> dict:
    features: list[dict] = []
    for element in raw.get("elements", []):
        tags = element.get("tags", {})
        geometry = element.get("geometry", [])
        if len(geometry) < 2:
            continue
        kind = tags.get("highway", "")
        if tags.get("waterway") == "river":
            kind = "river"
        elif tags.get("natural") == "water":
            kind = "water"
        elif tags.get("leisure") == "park":
            kind = "park"
        coordinates: list[list[float]] = []
        for point in geometry:
            coordinates.append([round(point["lon"], 6), round(point["lat"], 6)])
        features.append({"id": element["id"], "kind": kind, "name": tags.get("name", ""),
                         "points": coordinates})
    if not features:
        raise ValueError("No usable map features returned; existing map was preserved")
    return {"version": 1, "bounds": BOUNDS, "source": "OpenStreetMap contributors",
            "attribution": "(C) OPENSTREETMAP CONTRIBUTORS / ODbL", "license": "ODbL-1.0",
            "label": "ABQ / OSM", "features": features}


def city_archive(directory: Path) -> dict:
    # These two packages are map-conversion tools, not runtime dependencies.
    import shapefile
    from pyproj import Transformer
    for extension, expected in CHECKSUMS.items():
        path = directory / ("Streets." + extension)
        if not path.exists():
            response = requests.get(ARCHIVE_URL + extension, timeout=120)
            response.raise_for_status()
            path.write_bytes(response.content)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("Map source checksum mismatch: " + extension)
    projection = (directory / "Streets.prj").read_text()
    transformer = Transformer.from_crs(projection, "EPSG:4326", always_xy=True)
    features: list[dict] = []
    with shapefile.Reader(str(directory / "Streets")) as reader:
        for index, item in enumerate(reader.iterShapeRecords()):
            kind = "residential"
            code = int(item.record["FUNCTIONAL"])
            name = str(item.record["STREETNAME"])
            # City centerlines include drainage and rail features as well as streets.
            if code in (24, 25):
                kind = "drainage"
            elif code == 26:
                kind = "rail"
            elif code in (7, 17):
                kind = "motorway"
            elif code in (6, 8, 9, 18, 19):
                kind = "motorway_link"
            elif code == 2:
                kind = "primary"
            elif code in (3, 4, 5, 14, 15):
                kind = "secondary"
            points: list[list[float]] = []
            for x, y in item.shape.points:
                lon, lat = transformer.transform(x, y)
                points.append([round(lon, 6), round(lat, 6)])
            # Include intersecting segments, not only segments with a vertex inside.
            if not points:
                continue
            xs = [point[0] for point in points]
            ys = [point[1] for point in points]
            if max(xs) < BOUNDS[0] or min(xs) > BOUNDS[2] or max(ys) < BOUNDS[1] or min(ys) > BOUNDS[3]:
                continue
            parts = list(item.shape.parts) + [len(points)]
            for part in range(len(parts) - 1):
                segment = points[parts[part]:parts[part + 1]]
                if len(segment) >= 2:
                    features.append({"id": index, "kind": kind, "name": name, "points": segment})
    if not features:
        raise ValueError("Empty city road archive")
    # Metadata reports a north edge at 35.223848, less than the requested crop.
    bounds = [BOUNDS[0], BOUNDS[1], BOUNDS[2], 35.223848]
    return {"version": 1, "bounds": bounds, "source": "City of Albuquerque / AGIS",
            "attribution": "CITY OF ALBUQUERQUE / AGIS / ARCHIVE 2007-09",
            "license": "Original metadata: access restrictions None; use restrictions None",
            "source_url": ARCHIVE_URL + "shp.xml", "source_commit": ARCHIVE_COMMIT,
            "label": "ABQ / ARCHIVE", "vintage": "2007-2009 metadata", "features": features}


def write_map(extract: dict) -> Path:
    destination = ROOT / "assets/maps/albuquerque.json.gz"
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(".tmp")
    extract["downloaded"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    try:
        with temporary.open("wb") as stream:
            with gzip.GzipFile(fileobj=stream, mode="wb", mtime=0) as archive:
                archive.write(json.dumps(extract, separators=(",", ":")).encode())
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=("archive", "osm"), default="archive")
    parser.add_argument("--input", type=Path, help="Process an already downloaded Overpass JSON file")
    parser.add_argument("--archive-dir", type=Path, help="Reuse downloaded City Streets shapefile components")
    args = parser.parse_args()
    if args.input:
        extract = make_extract(json.loads(args.input.read_text()))
    elif args.source == "osm":
        response = requests.post("https://overpass-api.de/api/interpreter",
                                 data={"data": QUERY}, timeout=240)
        response.raise_for_status()
        extract = make_extract(response.json())
    elif args.archive_dir:
        extract = city_archive(args.archive_dir)
    else:
        with tempfile.TemporaryDirectory() as directory:
            extract = city_archive(Path(directory))
    destination = write_map(extract)
    print("Installed " + str(len(extract["features"])) + " real map features in " + str(destination))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

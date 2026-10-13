# Albuquerque offline map

`albuquerque.json.gz` contains **38,606 real geographic centerline features**
from the City of Albuquerque / AGIS: roads, drainage and rail. It is compressed
vector data; the application does not download map tiles or need a network at
runtime. Colors are applied by the renderer rather than baked into a raster.

## Provenance and limits

The city dataset is **historical**: source metadata records a 2007 export and
2009 metadata updates. The UI explicitly displays `ARCHIVE 2007-09`.
It does not claim current streets, closures or navigation accuracy.
The original metadata states **access restrictions: None; use restrictions: None**.
Attribution to City of Albuquerque / AGIS is retained on screen and in the file.

The shapefile is preserved in the QGIS teaching-data repository:
[Streets source and metadata, pinned commit](https://github.com/PacktPublishing/Mastering-Geospatial-Development-with-QGIS-3.x/tree/3dd047e61f079e856ddd8e802983fb8cb5652a09/Chapter06).
The conversion script verifies SHA-256 for all four downloaded shapefile
components and transforms NAD83 HARN / New Mexico Central US feet to WGS84
using pyproj. No original shapefiles or package caches are kept in this checkout.

The crop is approximately **34.94–35.223848 N, 106.86–106.44 W**. A thin boundary
marks the extract edge. Zooming beyond it cannot add coverage. The north-up
renderer uses a local equirectangular projection appropriate to this city scale.

## Reproduce the installed archive

```sh
python -m pip install -r scripts/requirements-map.txt
python scripts/download_map.py
```

This explicitly regenerates the bundled asset. The two conversion packages are
not needed to run the dashboard. `--archive-dir /path/to/components` reuses local
`Streets.shp`, `.shx`, `.dbf` and `.prj` files with the same checksum validation.

## Replace with current OpenStreetMap

```sh
python scripts/download_map.py --source osm
```

This optional download requires HTTPS access to `overpass-api.de`. The cloud
policy currently blocks it; a domain addition is saved in the environment draft.
It retrieves roads, Rio Grande river geometry, water and parks in a slightly
larger **34.94–35.26 N, 106.86–106.44 W** box. It makes one vector query, not a
bulk tile download. The existing map is preserved if download/conversion fails.

For an already downloaded Overpass response:

```sh
python scripts/download_map.py --input /path/to/response.json
```

An OSM replacement records its source/date and changes screen attribution to
© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright),
[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
Alternatively point `map.file` in `settings.toml` to another compatible vector
extract. Missing map data is visibly labeled, never replaced by invented roads.

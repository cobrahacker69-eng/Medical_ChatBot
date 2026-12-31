"""One-off, fixed-area OpenStreetMap import. Never called by Flask."""
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.request import Request, urlopen

from care import coordinates

SOURCE = "https://download.geofabrik.de/asia/india/southern-zone-latest.osm.pbf"
BOUNDS = [12.84, 77.45, 13.13, 77.77]
FIELDS = ("name", "name:en", "amenity", "healthcare", "addr:street", "addr:housenumber",
          "addr:city", "addr:postcode", "addr:suburb", "addr:place", "addr:district",
          "addr:neighbourhood", "contact:phone", "phone", "opening_hours", "emergency",
          "website", "contact:website", "healthcare:speciality")


def convert(data):
    if data.get("remark"):
        raise ValueError("Incomplete OSM extract")
    features, seen = [], set()
    south, west, north, east = BOUNDS
    for item in data["elements"]:
        t = item.get("tags", {})
        name = (t.get("name:en") or t.get("name") or "").strip()
        kind = t.get("amenity") or t.get("healthcare")
        p = item.get("center", item)
        lat, lon = p.get("lat"), p.get("lon")
        if not coordinates(dict(latitude=lat, longitude=lon)) or not (south <= lat <= north and west <= lon <= east):
            continue
        key = (name.casefold(), round(lat, 3), round(lon, 3))
        if not name or key in seen or kind not in ("hospital", "clinic"):
            continue
        seen.add(key)
        props = {k: t[k] for k in FIELDS if isinstance(t.get(k), str)}
        props.update(name=name, amenity=kind, osm=f"{item['type']}/{item['id']}")
        features.append(dict(type="Feature", geometry=dict(type="Point", coordinates=[lon, lat]), properties=props))
    return dict(type="FeatureCollection", features=features, region="Bengaluru", bounds=BOUNDS,
                source=SOURCE, attribution="OpenStreetMap contributors, ODbL 1.0",
                snapshot=data.get("osm3s", {}).get("timestamp_osm_base"),
                generated=datetime.now(timezone.utc).isoformat())


def read_pbf(path, nodes_only=False):
    import osmium
    # Two streaming passes. Retain only facility ways and their referenced node IDs.
    elements, ways, positions = [], [], {}
    tags = osmium.filter.TagFilter(*[(key, value) for key in ("amenity", "healthcare")
                                     for value in ("hospital", "clinic")])
    for obj in osmium.FileProcessor(str(path)).with_filter(tags):
        if nodes_only and obj.is_way():
            # Geofabrik orders nodes before ways. This lets us use all points
            # once we have read past the node stream, even during a resume.
            break
        props = dict(obj.tags)
        if not (props.get("name") or props.get("name:en")):
            continue
        if props.get("amenity") not in ("hospital", "clinic"):
            props["amenity"] = props.get("healthcare")
        record = dict(tags=props, id=obj.id)
        if obj.is_node() and obj.location.valid():
            elements.append(dict(record, type="node", lat=obj.location.lat, lon=obj.location.lon))
        elif obj.is_way() and obj.is_closed():
            refs = [node.ref for node in obj.nodes]
            positions.update(dict.fromkeys(refs))
            ways.append((dict(record, type="way"), refs))
    if positions:
        wanted = osmium.filter.IdFilter(list(positions))
        for node in osmium.FileProcessor(str(path), osmium.osm.NODE).with_filter(wanted):
            if node.location.valid():
                positions[node.id] = (node.location.lat, node.location.lon)
        for record, refs in ways:
            points = [positions[i] for i in refs]
            if points and all(points):
                lat, lon = [(min(xs) + max(xs))/2 for xs in zip(*points)]
                elements.append(dict(record, lat=lat, lon=lon))
    with osmium.io.Reader(str(path)) as reader:
        stamp = reader.header().get("osmosis_replication_timestamp")
    return dict(elements=elements, osm3s=dict(timestamp_osm_base=stamp or None))


def main():
    import argparse
    import shutil
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true", help="Download the large Southern Zone PBF")
    parser.add_argument("--nodes-only", action="store_true", help="Import only mapped facility points")
    args = parser.parse_args()
    root = Path(__file__).parent
    path = root / ".venv/southern-zone.osm.pbf"
    if args.download:
        req = Request(SOURCE, headers={"User-Agent": "MedInsight-Local-Import/2.2"})
        pending = path.with_suffix(".part")
        with urlopen(req, timeout=90) as response, pending.open("wb") as output:
            shutil.copyfileobj(response, output)
        pending.replace(path)
    collection = convert(read_pbf(path, args.nodes_only))
    collection["scope"] = "OSM nodes only" if args.nodes_only else "OSM nodes and closed ways"
    if not collection["features"]:
        raise ValueError("No usable facilities")
    target = root / "instance/care.geojson"
    target.parent.mkdir(exist_ok=True)
    temp = target.with_suffix(".tmp")
    temp.write_text(json.dumps(collection, ensure_ascii=False), encoding="utf8")
    temp.replace(target)
    print(len(collection["features"]), collection["snapshot"], target.stat().st_size)


if __name__ == "__main__":
    main()

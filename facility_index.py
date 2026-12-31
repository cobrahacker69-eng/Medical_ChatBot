"""Local OSM adapter. Directory facts are not evidence of service availability."""
from collections import defaultdict
from hashlib import sha256
from unicodedata import normalize
from urllib.parse import urlsplit
import re

from care import coordinates, kilometres


def text(value):
    return " ".join(value.split())[:240] if isinstance(value, str) else ""


def key(value):
    return " ".join(normalize("NFKC", value).casefold().split())


def adapt(feature):
    tags, geometry = feature["properties"], feature["geometry"]
    lon, lat = geometry["coordinates"]
    point = dict(latitude=lat, longitude=lon)
    name, category = text(tags["name"]), tags["amenity"]
    if (not name or category not in ("hospital", "clinic") or
            geometry["type"] != "Point" or not coordinates(point)):
        return None
    osm = tags.get("osm", "")
    if osm and (not isinstance(osm, str) or not re.fullmatch(r"(node|way)/[1-9][0-9]{0,17}", osm)):
        return None
    identifier = osm or "local-" + sha256(repr((name, category, lat, lon)).encode()).hexdigest()[:24]
    fields = {field: text(tags.get("addr:" + field)) for field in
              ("housenumber", "street", "neighbourhood", "suburb", "place", "city", "postcode")}
    fields = {k: v for k, v in fields.items() if v}
    areas = sorted({key(v) for k, v in fields.items() if k not in ("street", "housenumber")})
    result = dict(id=identifier, name=name, category=category, **point, addressFields=fields,
                  address=", ".join(dict.fromkeys(fields.values())), sourceName="OpenStreetMap",
                  sourceId=osm or None, coordinateSource="way centre" if osm.startswith("way/") else "point",
                  directions=f"https://www.openstreetmap.org/directions?to={lat}%2C{lon}",
                  categoryConflict=tags.get("healthcare") in ("hospital","clinic") and
                  tags["healthcare"] != category)
    if osm:
        result["source"] = "https://www.openstreetmap.org/" + osm
    phone = text(tags.get("contact:phone")) or text(tags.get("phone"))
    if phone:
        result["phone"] = phone
    if hours := text(tags.get("opening_hours")):
        result["hours"] = [hours]
    website = text(tags.get("contact:website")) or text(tags.get("website"))
    if re.fullmatch(r"https://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?:/[^\s\\]*)?", website) and urlsplit(website).hostname:
        result["website"] = website
    result["specialties"] = [s.strip() for s in text(tags.get("healthcare:speciality")).split(";") if s.strip()]
    result["missing"] = [field for field in ("address","phone","website","hours","specialties") if not result.get(field)]
    return category, point, areas, result


class Directory:
    def __init__(self, features):
        self.region = self.bounds = self.snapshot = self.generated = None
        self.areas = set()
        self.rows = []
        self.groups = defaultdict(list)
        self.names = defaultdict(set)
        self.entries = {}
        for feature in features:
            try:
                row = adapt(feature)
            except (KeyError, TypeError, AttributeError, ValueError):
                continue
            if not row:
                continue
            category, point, areas, record = row
            # Snapshot order is authoritative. Never collapse independent branches by name.
            if record["id"] in self.entries:
                continue
            self.entries[record["id"]] = record
            self.rows.append(row)
            self.areas.update(areas)
            self.names[category].add(record["name"])
            indexed = (point, record, key(record["name"]+" "+record["address"]))
            for area in [None, *areas]:
                self.groups[category, area].append(indexed)

    def supports(self, location):
        if "area" in location:
            return key(location["area"]) in self.areas
        if not self.bounds:
            return True
        south, west, north, east = self.bounds
        return south <= location["latitude"] <= north and west <= location["longitude"] <= east

    def search(self, location, kind, radius, query="", order="original", offset=0):
        category = "clinic" if kind == "medical_clinic" else "hospital"
        near = "area" not in location
        area = None if near else key(location["area"])
        if self.region == "Bengaluru" and area in ("bengaluru", "bangalore"):
            area = None
        terms = key(query).split()
        matches = []
        for point, record, normalized in self.groups.get((category, area), ()):
            if terms and not all(term in normalized for term in terms):
                continue
            km = kilometres(location, point) if near else 0
            if km <= radius:
                matches.append((km, record))
        if order == "name":
            matches.sort(key=lambda pair: key(pair[1]["name"]))
        elif near:
            matches.sort(key=lambda pair: pair[0])
        page = [dict(item, snapshot=self.snapshot, imported=self.generated,
                     **({"distance": round(km, 2)} if near else {}))
                for km, item in matches[offset:offset+10]]
        return {"places": page, "total": len(matches), "offset": offset}

    def find(self, location, kind, radius=25):
        return self.search(location, kind, radius)["places"]

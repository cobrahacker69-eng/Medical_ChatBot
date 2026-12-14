"""Opt-in US label lookup and local OSM extract search."""
import json
from pathlib import Path
import re
from time import monotonic
from urllib.parse import urlencode

from care import coordinates, distance
from local_demo import Window
from providers import RX, FDA, fetch, Unavailable
from topics import DRUGS
from labels import extract_label


class Medicines:
    def __init__(self):
        self.cache = {}
        self.calls = Window(10)
        self.daily = Window(200, 86400)

    def search(self, name):
        if name not in DRUGS.values():
            raise Unavailable()
        expires, results = self.cache.get(name, (0, []))
        if expires > monotonic():
            return [dict(r, origin="Cached US medication information") for r in results]
        if not self.calls.take() or not self.daily.take():
            raise Unavailable()
        results = []
        query = {"name": name, "search": 0}
        try:
            ids = json.loads(fetch(RX, params=query))["idGroup"]["rxnormId"]
            if isinstance(ids, list) and len(ids) == 1 and re.fullmatch(r"[0-9]+", ids[0]):
                results.append(dict(text=f"RxNorm identifies {name} with concept ID {ids[0]}.",
                                    url=RX+"?"+urlencode(query), title=name, provider="RxNorm",
                                    origin="Live terminology lookup"))
        except (ValueError, TypeError, KeyError, RecursionError, Unavailable):
            pass
        query = {"search": f'openfda.generic_name.exact:"{name.upper()}"', "limit": 3}
        try:
            rows = json.loads(fetch(FDA, params=query, limit=2097152))["results"]
            card = extract_label(rows, name)
            if not card:
                raise Unavailable()
            # Keep structured product data out of the generative model.
            for title in list(card["sections"]) or ["Product details"]:
                results.append(dict(text=title, card=card, url=FDA+"?"+urlencode(query),
                                    title=name, provider="openFDA", origin="Live US label"))
        except (ValueError, AttributeError, IndexError, TypeError, KeyError, RecursionError, Unavailable):
            pass
        if not results:
            raise Unavailable()
        self.cache[name] = monotonic()+43200, results
        return results


class RegionalCare:
    @classmethod
    def load(cls):
        path = Path(__file__).parent / "instance" / "care.geojson"
        try:
            if path.stat().st_size > 10000000:
                return None
            data = json.loads(path.read_bytes())
            service = cls(data["features"])
            service.region = data.get("region")
            service.bounds = data.get("bounds")
            service.snapshot = data.get("snapshot") or data.get("generated")
            if service.region == "Bengaluru":
                service.areas.update(["bengaluru", "bangalore"])
            return service if service.rows else None
        except (OSError, TypeError, KeyError, ValueError, RecursionError):
            return None

    def __init__(self, features):
        self.rows = []
        self.region = self.bounds = self.snapshot = None
        self.areas = set()
        for feature in features:
            try:
                tags = feature["properties"]
                geom = feature["geometry"]
                if geom["type"] != "Point" or tags["amenity"] not in ("clinic", "hospital"):
                    continue
                lon, lat = geom["coordinates"]
                point = dict(latitude=lat, longitude=lon)
                if not coordinates(point) or not isinstance(tags["name"], str) or not tags["name"].strip():
                    continue
                address = ", ".join(str(tags[k]) for k in ("addr:housenumber", "addr:street", "addr:city", "addr:postcode") if tags.get(k))
                result = dict(name=tags["name"], address=address, **point,
                              directions=f"https://www.openstreetmap.org/directions?to={lat}%2C{lon}")
                phone = tags.get("contact:phone") or tags.get("phone")
                if isinstance(phone, str):
                    result["phone"] = phone
                areas = [str(tags[k]).strip().casefold() for k in ("addr:city", "addr:postcode", "addr:suburb", "addr:place", "addr:neighbourhood") if tags.get(k)]
                self.areas.update(areas)
                if tags.get("osm") and re.fullmatch(r"(node|way)/\d+", tags["osm"]):
                    result["source"] = "https://www.openstreetmap.org/" + tags["osm"]
                if isinstance(tags.get("opening_hours"), str):
                    result["hours"] = [tags["opening_hours"]]
                self.rows.append((tags["amenity"], point, areas, result))
            except (TypeError, ValueError, KeyError, AttributeError):
                continue

    def supports(self, location):
        if "area" in location:
            return location["area"].strip().casefold() in self.areas
        if not self.bounds:
            return True
        south, west, north, east = self.bounds
        return south <= location["latitude"] <= north and west <= location["longitude"] <= east

    def find(self, location, kind, radius=25):
        matches = []
        for category, point, areas, result in self.rows:
            if category != ("clinic" if kind == "medical_clinic" else "hospital"):
                continue
            if "area" in location:
                term = location["area"].strip().casefold()
                if term in areas or (self.region == "Bengaluru" and term in ("bengaluru", "bangalore")):
                    matches.append(result)
            else:
                km = distance(location, point)
                if km <= radius:
                    matches.append(dict(result, distance=km))
        return sorted(matches, key=lambda r: r.get("distance", 0))[:10]

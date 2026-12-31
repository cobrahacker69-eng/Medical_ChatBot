"""Opt-in US label lookup and local OSM extract search."""
import json
from pathlib import Path
import re
from time import monotonic
from urllib.parse import urlencode

from facility_index import Directory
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


class RegionalCare(Directory):
    @classmethod
    def load(cls):
        path = Path(__file__).parent / "instance" / "care.geojson"
        try:
            if path.stat().st_size > 10000000:
                return None
            data = json.loads(path.read_bytes())
            service = cls(data["features"])
            service.generated = data.get("generated")
            service.region = data.get("region")
            service.bounds = data.get("bounds")
            service.snapshot = data.get("snapshot") or data.get("generated")
            if service.region == "Bengaluru":
                service.areas.update(["bengaluru", "bangalore"])
            return service if service.rows else None
        except (OSError, TypeError, KeyError, ValueError, RecursionError):
            return None

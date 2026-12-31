"""Optional Places (New) demonstration. No dependency on chat or chat state."""
from math import asin, cos, radians, sin, sqrt
import re
from urllib.parse import urlencode

from local_demo import Window
from providers import NEARBY, TEXT_SEARCH, Unavailable, post_json

FIELDS = ("id", "displayName", "formattedAddress", "location", "internationalPhoneNumber",
          "regularOpeningHours.weekdayDescriptions", "attributions")


def coordinates(point):
    if not isinstance(point, dict) or set(point) != {"latitude", "longitude"}:
        return False
    return all(type(point[k]) in (float, int) and -limit <= point[k] <= limit
               for k, limit in (("latitude", 90), ("longitude", 180)))


def valid(location, kind):
    if kind not in ("hospital", "medical_clinic"):
        return False
    if coordinates(location):
        return True
    if not isinstance(location, dict) or set(location) != {"area"}:
        return False
    area = location["area"]
    return (isinstance(area, str) and 2 <= len(area) <= 60 and len(area.split()) <= 5
            and bool(re.fullmatch(r"[^\W\d_][^\W\d_ .,'-]*(?:[ .,'-][^\W\d_]+)*|[A-Za-z0-9 -]{3,10}", area))
            and any(c.isalnum() for c in area))


def kilometres(a, b):
    lat1, lat2 = radians(a["latitude"]), radians(b["latitude"])
    delta = radians(b["longitude"] - a["longitude"])
    value = sin((lat2 - lat1) / 2)**2 + cos(lat1) * cos(lat2) * sin(delta / 2)**2
    return 12742 * asin(sqrt(min(1, value)))


def distance(a, b):
    return round(kilometres(a, b), 1)


class Places:
    def __init__(self, key):
        self.key = key
        self.calls = Window(10)

    def find(self, location, kind):
        if not valid(location, kind) or not self.calls.take():
            raise Unavailable()
        if "area" in location:
            endpoint = TEXT_SEARCH
            body = dict(textQuery=kind.replace("_", " ") + " in " + location["area"],
                        includedType=kind, strictTypeFiltering=True, pageSize=5)
        else:
            endpoint = NEARBY
            body = dict(includedTypes=[kind], rankPreference="DISTANCE", maxResultCount=5,
                        locationRestriction=dict(circle=dict(center=location, radius=10000.0)))
        data = post_json(endpoint, body, {"X-Goog-Api-Key": self.key,
                         "X-Goog-FieldMask": ",".join("places." + field for field in FIELDS)})
        places = data.get("places", [])
        if not isinstance(places, list):
            raise Unavailable()
        results = []
        for item in places[:5]:
            if not isinstance(item, dict) or item.get("attributions"):
                # Omit listings requiring additional third-party attribution in this foundation.
                continue
            title = item.get("displayName")
            name = title.get("text") if isinstance(title, dict) else None
            address, identifier = item.get("formattedAddress"), item.get("id")
            if not all(isinstance(v, str) and 0 < len(v) <= 400 for v in (name, address, identifier)):
                continue
            result = dict(name=name, address=address)
            result["directions"] = "https://www.google.com/maps/dir/?" + urlencode(
                dict(api=1, destination=address, destination_place_id=identifier))
            if coordinates(location) and coordinates(item.get("location")):
                result["distance"] = distance(location, item["location"])
            phone = item.get("internationalPhoneNumber")
            if isinstance(phone, str) and re.fullmatch(r"\+[\d ()-]{6,25}", phone):
                result["phone"] = phone
            hours = item.get("regularOpeningHours")
            days = hours.get("weekdayDescriptions") if isinstance(hours, dict) else None
            if isinstance(days, list) and len(days) == 7 and all(isinstance(d, str) and len(d) < 200 for d in days):
                result["hours"] = days
            results.append(result)
        return results

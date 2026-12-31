"""Offline audit of the retained public OSM snapshot. No geolocation requests."""
from collections import Counter
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from care import coordinates, valid

data = json.loads((ROOT / "instance/care.geojson").read_bytes())
features = data.pop("features")
tags = [row["properties"] for row in features]
points = [tuple(row["geometry"]["coordinates"]) for row in features]
areas = {str(v).casefold().strip() for t in tags for k,v in t.items()
         if k in ("addr:city","addr:postcode","addr:suburb","addr:place","addr:neighbourhood") and v}
audit = dict(data, total=len(tags), categories=Counter(t["amenity"] for t in tags),
             named=sum(bool(t.get("name","").strip()) for t in tags),
             valid=sum(coordinates(dict(latitude=y,longitude=x)) for x,y in points),
             duplicateIDs=len(tags)-len({t["osm"] for t in tags}),
             coincident=len(tags)-len(set(points)),
             repeatedNameCell=len(tags)-len({(t["name"].casefold(),round(x,3),round(y,3))
                                           for t,(x,y) in zip(tags,points)}),
             noAddress=sum(not any(t.get("addr:"+field) for field in ("city","street","postcode","housenumber","place","suburb","neighbourhood")) for t in tags),
             missingPhone=sum(not (t.get("contact:phone") or t.get("phone")) for t in tags),
             fields=Counter(k for t in tags for k in t),areas=len(areas),
             legacyInvalidAreas=sum(not valid(dict(area=a),"hospital") for a in areas),
             conflictingClinicHospital=sum(t.get("healthcare") in ("clinic","hospital")
                                          and t["healthcare"]!=t["amenity"] for t in tags))
print(json.dumps(audit,indent=2))

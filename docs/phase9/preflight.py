"""Local-only inventory and migration preflight. Does not connect to a database."""
from ast import parse, Assign, literal_eval
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def require(value, message):
    if not value:
        raise SystemExit(message)


def main():
    from medical_reports.config import LIMITS
    from medical_reports.education import INTERPRETATION_ENABLED
    from medical_reports.ocr import MODEL, MODEL_HASH
    require(not (LIMITS.permanent_storage or LIMITS.external_processing or INTERPRETATION_ENABLED),
            "Medical safety switch changed")
    parent = None
    for script in sorted((ROOT/"migrations/versions").glob("*.py")):
        fields = {node.targets[0].id: literal_eval(node.value) for node in parse(script.read_bytes()).body
                  if isinstance(node, Assign) and getattr(node.targets[0],"id",None) in ("revision","down_revision")}
        require(fields["down_revision"] == parent and fields["revision"] == script.stem, "Check migration chain")
        parent = fields["revision"]
    require(parent == "003_preference", "Unexpected local head")
    exclusions = json.loads((ROOT/"vercel.json").read_bytes())["git"]["deploymentEnabled"]
    require(exclusions.get("feature/medicare-upgrade") is False, "Branch deployment policy changed")
    for name, item in json.loads((HERE/"packages.json").read_bytes()).items():
        require(version(name) == item["version"], "Package drift in "+name)
    require(sha256(MODEL.read_bytes()).hexdigest()==MODEL_HASH, "English model mismatch")
    for path, digest in json.loads((ROOT/"docs/phase7/leaflet.json").read_bytes())["sha256"].items():
        require(sha256((ROOT/"public/vendor/leaflet"/path).read_bytes()).hexdigest()==digest,
                "Leaflet distribution mismatch")
    print("Local controls, versions, model and Leaflet passed. Local migration head", parent)


if __name__ == "__main__":
    main()

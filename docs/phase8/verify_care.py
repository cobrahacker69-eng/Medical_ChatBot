"""Verify both local copies. Optional recovery exclusively creates a missing file."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SHA = "f17e31d2fe65fbd0571eb52d4a9bf4e7b37b118beead6f63815505f8fe14b6e3"


def checked(path):
    if path.is_symlink() or path.stat().st_size > 10000000:
        raise ValueError("Unsafe directory file")
    body = path.read_bytes()
    if hashlib.sha256(body).hexdigest() != SHA:
        raise ValueError("Unexpected snapshot checksum")
    return body


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--restore-missing", action="store_true")
    args = parser.parse_args()
    live = ROOT/"instance/care.geojson"
    backup = ROOT/"instance/phase7-recovery/care.geojson"
    body = checked(backup)
    if args.restore_missing:
        with live.open("xb") as handle:
            handle.write(body)
    checked(live)
    audit = ROOT/"docs/phase7/inventory.py"
    if json.loads(subprocess.check_output([sys.executable, "-B", str(audit)])) != json.loads(audit.with_suffix(".json").read_bytes()):
        raise ValueError("Directory inventory mismatch")
    print("Live and recovery SHA-256 match the Phase 7 inventory of 1837 facilities.")

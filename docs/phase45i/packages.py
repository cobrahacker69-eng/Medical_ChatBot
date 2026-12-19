"""Read only public PyPI release advisory metadata for installed public packages."""
import importlib.metadata as meta
import json,urllib.request,concurrent.futures
from pathlib import Path
names="alembic blinker certifi charset-normalizer click Flask greenlet gunicorn idna itsdangerous Jinja2 Mako MarkupSafe osmium pip psycopg psycopg-binary requests SQLAlchemy typing_extensions tzdata urllib3 Werkzeug".split()
def check(name):
    version=meta.version(name)
    try:
        with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{version}/json",timeout=8) as f:
            ids=[v["id"] for v in json.load(f)["vulnerabilities"] if not v.get("withdrawn")]
    except Exception as exc:
        ids=type(exc).__name__
    return [name,version,ids]
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    rows=list(pool.map(check,names))
Path(__file__).with_suffix(".json").write_text(json.dumps(rows,indent=2))
print([row for row in rows if row[2]])

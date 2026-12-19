"""Offline-capable, staged MedlinePlus health-topic index builder."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sqlite3
from uuid import uuid4
from time import perf_counter
from urllib.request import build_opener, HTTPRedirectHandler
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from knowledge import DB, CREDIT, URL, VERSION, normalize

BASE = "https://medlineplus.gov/xml/"
ARCHIVE = r"mplus_topics_compressed_(\d{4}-\d\d-\d\d)\.zip"
MAX_BYTES = 10_000_000
SCHEMA = """
CREATE TABLE release(source TEXT, digest TEXT PRIMARY KEY, published TEXT, imported TEXT, credit TEXT);
CREATE TABLE topic(id INTEGER PRIMARY KEY,title TEXT, normalized TEXT UNIQUE,url TEXT UNIQUE,summary TEXT);
CREATE TABLE term(topic INTEGER REFERENCES topic,kind TEXT,name TEXT,normalized TEXT,mesh_id TEXT,
 PRIMARY KEY(topic,kind,normalized,mesh_id));
CREATE INDEX by_term ON term(normalized);
CREATE TABLE category(id INTEGER PRIMARY KEY,name TEXT UNIQUE);
CREATE TABLE membership(topic INTEGER REFERENCES topic,category INTEGER REFERENCES category,
 PRIMARY KEY(topic,category));
CREATE INDEX by_category ON membership(category,topic);
CREATE TABLE related(topic INTEGER REFERENCES topic,target INTEGER REFERENCES topic DEFERRABLE INITIALLY DEFERRED,
 PRIMARY KEY(topic,target));
CREATE VIRTUAL TABLE search USING fts5(title,terms,summary);
CREATE TABLE passage(id INTEGER PRIMARY KEY,topic INTEGER NOT NULL REFERENCES topic,
 ordinal INTEGER NOT NULL,section TEXT NOT NULL,body TEXT NOT NULL, UNIQUE(topic,ordinal));
CREATE VIRTUAL TABLE passage_search USING fts5(section,body);
"""


class Summary(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        if tag in ("p","p.","br","li","h2","h3","h4","td","th"):
            self.parts.append("\n")
        elif tag not in ("strong","a","em","ul","ol","table","tr","thead","tbody","u","img","b","i","span"):
            raise ValueError("Unexpected summary markup")

    def text(self, html):
        self.feed(html)
        self.close()
        return "\n".join(" ".join(line.split()) for line in "".join(self.parts).splitlines() if line.strip())


def fetch(url, limit):
    class Direct(HTTPRedirectHandler):
        def redirect_request(self, *args):
            raise ValueError("Unexpected redirect")
    with build_opener(Direct).open(url, timeout=30) as response:
        raw = response.read(limit + 1)
        if len(raw) > limit:
            raise ValueError("Download too large")
        return raw


def official(url):
    match = re.fullmatch(re.escape(BASE) + ARCHIVE, url)
    if not match:
        raise ValueError("Expected a dated official MedlinePlus topic archive")
    return match[1]


def parse(raw, date):
    if len(raw) > MAX_BYTES:
        raise ValueError("Archive too large")
    with ZipFile(BytesIO(raw)) as z:
        info, = z.infolist()
        if info.filename != f"mplus_topics_{date}.xml" or info.file_size > 80_000_000:
            raise ValueError("Invalid archive member")
        xml = z.read(info).decode("utf-8")  # ZipFile checks CRC at EOF
    xml = xml.replace('<!DOCTYPE health-topics PUBLIC "-//NLM//DTD health-topics //EN" "https://medlineplus.gov/xml/mplus_topics.dtd">', "")
    if "\0" in xml or re.search(r"<!\s*(DOCTYPE|ENTITY)", xml, re.I):
        raise ValueError("Unsafe XML")
    root = ET.fromstring(xml)
    published = datetime.strptime(root.attrib["date-generated"], "%m/%d/%Y %H:%M:%S")
    if (root.tag != "health-topics" or published.date().isoformat() != date
            or len(root.findall("health-topic")) != int(root.attrib["total"])):
        raise ValueError("Invalid release metadata")
    return root


def insert(db, node):
    tid = int(node.attrib["id"])
    title, url = node.attrib["title"].strip(), node.attrib["url"]
    if not URL.fullmatch(url) or not normalize(title):
        raise ValueError("Invalid topic metadata")
    summary = Summary().text(node.findtext("full-summary", ""))
    db.execute("INSERT INTO topic VALUES(?,?,?,?,?)", (tid,title,normalize(title),url,summary))
    section = ""
    ordinal = 0
    block = []
    for line in [*summary.splitlines(), ""]:
        heading = line.endswith("?") and len(line) <= 160
        # A colon and the following list are one unit. Never index a lone bullet.
        if block and (heading or not line or (block[-1].endswith(".") and not block[0].endswith(":"))):
            ordinal += 1
            db.execute("INSERT INTO passage(topic,ordinal,section,body) VALUES(?,?,?,?)",
                       (tid,ordinal,section,"\n".join(block)))
            block = []
        if heading:
            section = line
        elif line:
            block.append(line)
    for kind, path in (("alias","also-called"), ("reference","see-reference"), ("mesh","mesh-heading/descriptor")):
        for term in node.findall(path):
            name = " ".join((term.text or "").split())
            if normalize(name):
                db.execute("INSERT OR IGNORE INTO term VALUES(?,?,?,?,?)",
                           (tid,kind,name,normalize(name),term.get("id","")))
    for group in node.findall("group"):
        gid, name = int(group.attrib["id"]), group.text.strip()
        db.execute("INSERT INTO category VALUES(?,?) ON CONFLICT(id) DO NOTHING", (gid,name))
        if db.execute("SELECT name FROM category WHERE id=?", (gid,)).fetchone()[0] != name:
            raise ValueError("Inconsistent category")
        db.execute("INSERT OR IGNORE INTO membership VALUES(?,?)", (tid,gid))
    for other in node.findall("related-topic"):
        db.execute("INSERT OR IGNORE INTO related VALUES(?,?)", (tid,int(other.attrib["id"])))


def build(raw, url, dest=DB):
    start = perf_counter()
    root = parse(raw, official(url))
    digest = sha256(raw).hexdigest()
    dest = Path(dest)
    dest.parent.mkdir(exist_ok=True, parents=True)
    stage = dest.with_name(f".medline-{uuid4()}.sqlite")
    stage.touch(exist_ok=False)
    try:
        with closing(sqlite3.connect(stage)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute(f"PRAGMA user_version={VERSION}")
            db.executescript(SCHEMA)
            stamp = datetime.now(timezone.utc).isoformat()
            db.execute("INSERT INTO release VALUES(?,?,?,?,?)",
                       (url,digest,root.attrib["date-generated"],stamp,CREDIT))
            for node in root.findall("health-topic"):
                if node.get("language") == "English":
                    insert(db,node)
            db.execute("""INSERT INTO search(rowid,title,terms,summary)
                SELECT id,title,(SELECT group_concat(name,' ') FROM term WHERE topic=id),summary FROM topic""")
            db.execute("INSERT INTO search(search) VALUES('integrity-check')")
            db.execute("INSERT INTO passage_search(rowid,section,body) SELECT id,section,body FROM passage")
            db.execute("INSERT INTO passage_search(passage_search) VALUES('integrity-check')")
            db.commit()
            counts = {table: db.execute("SELECT count(*) FROM " + table).fetchone()[0]
                      for table in ("topic","category","membership","related","search","term","passage","passage_search")}
            terms = dict(db.execute("SELECT kind,count(*) FROM term GROUP BY kind"))
            distinct = dict(db.execute("SELECT kind,count(DISTINCT normalized) FROM term GROUP BY kind"))
            groups = dict(db.execute("SELECT name,count(*) FROM membership JOIN category ON category=id GROUP BY name"))
            summaries = db.execute("SELECT count(*) FROM topic WHERE summary<>''").fetchone()[0]
            if (counts["topic"] < 900 or counts["topic"] != counts["search"] or summaries < 900
                    or counts["passage"] < summaries or counts["passage"] != counts["passage_search"]
                    or len(groups) < 30 or counts["related"] < 1000 or terms.get("alias",0) < 500
                    or db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]
                    or db.execute("PRAGMA foreign_key_check").fetchone()):
                raise ValueError("Incomplete or damaged index")
        os.replace(stage, dest)
        return dict(url=url, sha256=digest, imported=stamp, published=root.attrib["date-generated"],
                    schema=VERSION, counts=counts, terms=terms, distinct=distinct, summaries=summaries, groups=groups,
                    bytes=dest.stat().st_size, seconds=round(perf_counter()-start,3))
    finally:
        stage.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Local official ZIP, requires --sha256")
    parser.add_argument("--url")
    parser.add_argument("--sha256")
    args = parser.parse_args()
    url = args.url
    if args.archive:
        if not args.sha256:
            parser.error("Supply the trusted SHA-256 for offline imports")
        url = url or BASE + args.archive.name
        official(url)
        with args.archive.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
    else:
        if not url:
            page = fetch("https://medlineplus.gov/xml.html", 500000).decode()
            url = max(m[0] for m in re.finditer(re.escape(BASE) + ARCHIVE, page))
        official(url)
        raw = fetch(url, MAX_BYTES)
    if args.sha256 and args.sha256.lower() != sha256(raw).hexdigest():
        parser.error("SHA-256 mismatch")
    report = build(raw,url)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

"""Read-only public topic retrieval. No chat or account state."""
from contextlib import closing
from pathlib import Path
import re
import sqlite3
import unicodedata

DB = Path(__file__).resolve().parent / "instance" / "medline.sqlite"
VERSION = 2
CREDIT = "Courtesy of MedlinePlus from the National Library of Medicine"
URL = re.compile(r"https://medlineplus\.gov/[a-z0-9-]+\.html")
# Application navigation labels, never disease predictions or source synonyms.
ROUTES = {
    "stomach pain":"abdominal pain", "pain in my stomach":"abdominal pain",
    "ear pain":"ear disorders", "earache":"ear disorders", "pain in my ears":"ear disorders",
    "toothache":"tooth disorders", "joint pain":"joint disorders", "skin rash":"rashes",
    "rash":"rashes", "urinary symptoms":"urine and urination", "eye discomfort":"eye diseases",
    "respiratory symptoms":"breathing problems",
}


def normalize(value):
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", value).casefold()))


class Library:
    def __init__(self, path=DB):
        self.path = Path(path)

    def available(self):
        try:
            with closing(sqlite3.connect(self.path.resolve().as_uri()+"?mode=ro",uri=True,timeout=.25)) as db:
                return (db.execute("PRAGMA user_version").fetchone()[0]==VERSION
                        and bool(db.execute("SELECT id FROM passage LIMIT 1").fetchone()))
        except (sqlite3.Error,OSError):
            return False

    def terms(self, topic):
        try:
            with closing(sqlite3.connect(self.path.resolve().as_uri()+"?mode=ro",uri=True,timeout=.25)) as db:
                return [r[0] for r in db.execute("SELECT name FROM term WHERE topic=? ORDER BY kind,name LIMIT 5",(topic,))]
        except (sqlite3.Error,OSError):
            return []

    def passages(self, topic, tokens):
        """Return a bounded shortlist within an independently matched topic.

        None indicates an unavailable index. Empty lists are valid misses.
        """
        if type(topic) is not int or not tokens:
            return []
        words = list(dict.fromkeys(normalize(" ".join(tokens[:12])[:180]).split()))
        if not words:
            return []
        query = " OR ".join('"'+word+'"' for word in words[:12])
        try:
            with closing(sqlite3.connect(self.path.resolve().as_uri()+"?mode=ro",uri=True,timeout=.25)) as db:
                db.row_factory = sqlite3.Row
                db.execute("PRAGMA trusted_schema=OFF")
                db.execute("PRAGMA query_only=ON")
                if db.execute("PRAGMA user_version").fetchone()[0] != VERSION:
                    return None
                groups = tuple(r[0] for r in db.execute(
                    "SELECT name FROM membership JOIN category ON id=category WHERE topic=? LIMIT 44",(topic,)))
                terms = tuple(r[0] for r in db.execute("SELECT name FROM term WHERE topic=? LIMIT 32",(topic,)))
                low,high = db.execute("SELECT min(id),max(id) FROM passage WHERE topic=?",(topic,)).fetchone()
                hits = db.execute("""SELECT p.id,p.ordinal,p.section,p.body FROM passage_search
                    JOIN passage p ON p.id=passage_search.rowid WHERE p.topic=? AND passage_search MATCH ?
                    AND passage_search.rowid BETWEEN ? AND ?
                    ORDER BY bm25(passage_search,2,1),p.ordinal LIMIT 12""",(topic,query,low,high)).fetchall()
                first = db.execute("SELECT id,ordinal,section,body FROM passage WHERE topic=? ORDER BY ordinal LIMIT 3",
                                   (topic,)).fetchall()
                return list({p["id"]:dict(p,groups=groups,terms=terms,topic=topic)
                             for p in [*hits,*first]}.values())
        except (sqlite3.Error,OSError,ValueError,TypeError):
            return None

    def search(self, query, group=None, limit=5, *, exact=False, related=False):
        if not isinstance(query,str) or len(query)>120 or not 1 <= len(normalize(query).split()) <= 12:
            return []
        key = normalize(query)
        if key in {"pain","joint","blunt","grass"} or type(limit) is not int or (
                group is not None and (not isinstance(group,str) or len(group)>120)):
            return []
        limit = min(20,max(1,limit))
        try:
            with closing(sqlite3.connect(self.path.resolve().as_uri()+"?mode=ro", uri=True, timeout=.25)) as db:
                db.row_factory = sqlite3.Row
                db.execute("PRAGMA trusted_schema=OFF")
                db.execute("PRAGMA query_only=ON")
                if db.execute("PRAGMA user_version").fetchone()[0] != VERSION:
                    return []
                release = db.execute("SELECT * FROM release").fetchone()
                title = ROUTES.get(key,key)
                clause = """ AND (? IS NULL OR id IN (SELECT topic FROM membership m
                        JOIN category c ON m.category=c.id WHERE c.name=? COLLATE NOCASE))"""
                rows = db.execute("""SELECT * FROM topic WHERE normalized=?""" + clause,
                                  (title,group,group)).fetchall()
                match = "navigation" if key != title else "title"
                if not rows and title == key:
                    rows = db.execute("""SELECT * FROM topic WHERE id IN
                        (SELECT topic FROM term WHERE normalized=?)""" + clause + " ORDER BY title LIMIT ?",
                        (key,group,group,max(2,limit))).fetchall()
                    match = "term"
                if related:
                    if len(rows) != 1:
                        return []
                    rows = db.execute("""SELECT * FROM topic WHERE id IN
                        (SELECT target FROM related WHERE topic=?) ORDER BY title LIMIT ?""",
                        (rows[0]["id"],limit)).fetchall()
                    match = "related"
                elif not rows and not exact and key == title and "pain" not in key.split():
                    expression = " AND ".join('"' + word + '"' for word in key.split())
                    rows = db.execute("""SELECT t.* FROM search JOIN topic t ON search.rowid=t.id
                        WHERE search MATCH ?""" + clause + " ORDER BY bm25(search,12,6,1),t.title LIMIT ?",
                        (expression,group,group,limit)).fetchall()
                    match = "fulltext"
                if exact and len(rows) != 1:
                    return []
                return [dict(row, match=match, release=release["published"], source=release["source"],
                             digest=release["digest"], attribution=CREDIT)
                        for row in rows[:limit] if URL.fullmatch(row["url"])]
        except (OSError,sqlite3.Error,TypeError,IndexError):
            return []

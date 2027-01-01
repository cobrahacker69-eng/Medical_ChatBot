"""Private process memory. All registry operations share the session registry lock."""
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from threading import BoundedSemaphore, Thread, Event
from time import monotonic, sleep
from uuid import uuid4

from .config import LIMITS
from .contracts import Metadata
from .lifecycle import Failure, State


class IntakeError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


@dataclass(slots=True, repr=False)
class Record:
    owner: tuple
    meta: Metadata
    kind: str
    deadline: float
    body: bytes | None = None
    claimed: bool = False
    acknowledged: bool = False
    job: Event | None = None
    attempts: int = 0
    outcome: str = "waiting"
    results: tuple = ()
    labs: dict | None = None
    lab_revision: int = 0
    lab_partial: bool = False


def now():
    return datetime.now(timezone.utc)


class Store:
    def __init__(self, sessions, *, ttl=LIMITS.ttl_seconds, count=3,
                 per_session=10*1024**2, total=32*1024**2):
        for value, maximum in ((ttl, LIMITS.ttl_seconds), (count, 3),
                               (per_session, 10*1024**2), (total, 32*1024**2)):
            if type(value) is not int or not 1 <= value <= maximum:
                raise ValueError("invalid_limit")
        self.ttl, self.count, self.per_session, self.total = ttl, count, per_session, total
        self.sessions = sessions
        self.records = {}
        self.slot = BoundedSemaphore(1)
        self.started = False

    def _janitor(self):
        while True:
            sleep(5)
            try:
                with self.sessions.lock:
                    self.prune()
                    if not self.records:
                        self.started = False
                        return
            except Exception:
                # Access checks are independent. Retry on the next tick.
                continue

    def sweep(self):
        with self.sessions.lock:
            self.prune()

    def live(self, owner):
        sid, uid, binding = owner
        s = self.sessions.entries.get(sid)
        t = monotonic()
        return (s is not None and s.sid == sid and s.get("identity", {}).get("uid") == uid
                and s.get("document_binding") == binding and t-s.last <= 1200 and t-s.born <= 28800)

    def prune(self):
        for key, row in list(self.records.items()):
            if not self.live(row.owner) or monotonic() >= row.deadline or now() >= row.meta.expires:
                self.drop(key, State.EXPIRED)

    def revoke(self, sid):
        for key, row in list(self.records.items()):
            if row.owner[0] == sid:
                self.drop(key, State.DELETED)

    def drop(self, key, target):
        row = self.records.pop(key, None)
        if row is None:
            return
        from operations import record
        record("cleanup")
        # Detach first. Even a failed transition cannot restore access.
        row.body = None
        row.results = ()
        row.labs = None
        if row.job:
            row.job.set()
        stamp = now()
        if target is not State.DELETED:
            if stamp >= row.meta.expires:
                target = State.EXPIRED
            elif target is State.EXPIRED:
                target = State.DELETED
        row.meta = row.meta.transition(target, max(stamp, row.meta.created),
                                       failure=Failure.CORRUPT if target is State.FAILED else None)

    def reserve(self, owner, size, kind, *, acknowledged):
        if acknowledged is not True:
            raise IntakeError(400, "Temporary use must be acknowledged.")
        self.prune()
        mine = [r for r in self.records.values() if r.owner == owner]
        if (len(mine) >= self.count or sum(r.meta.size for r in mine)+size > self.per_session
                or sum(r.meta.size for r in self.records.values())+size > self.total
                or len(self.records) >= 32):
            raise IntakeError(429, "Temporary storage full. Delete a report or wait for expiry.")
        if not self.started:
            Thread(target=self._janitor, daemon=True, name="document-expiry").start()
            self.started = True
        stamp = now()
        meta = Metadata(uuid4(), owner[2], size, stamp, stamp+timedelta(seconds=self.ttl))
        key = str(meta.document_id)
        self.records[key] = Record(owner, meta, kind, monotonic()+min(90, self.ttl),
                                   acknowledged=True)
        return key

    def owned(self, owner, key):
        row = self.records.get(key)
        if row is None or row.owner != owner:
            raise IntakeError(404, "Document unavailable. Refresh the list.")
        if monotonic() >= row.deadline or now() >= row.meta.expires:
            self.drop(key, State.EXPIRED)
            raise IntakeError(410, "Document expired. Select it again to start over.")
        return row

    def publish(self, row, data, pages):
        meta = replace(row.meta, kind=row.kind, pages=pages)
        row.meta = meta.transition(State.VALIDATED, now())
        row.deadline += self.ttl-min(90, self.ttl)
        row.body = data
        return row.meta.public(now())

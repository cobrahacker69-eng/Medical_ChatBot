"""One bounded worker shared with intake. No queued work and no request/session in child."""
import json
import os
from pathlib import Path
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import monotonic

from .config import LIMITS
from .lifecycle import Failure, State
from .quality import decode, WIRE_BYTES
from .store import IntakeError, now
from .ocr import available

ATTEMPTS = 2


def run(data, kind, count, stop, timeout=LIMITS.timeout_seconds):
    preview=kind.startswith("preview-")
    args = [getattr(sys, "_base_executable", sys.executable), "-I", "-S", "-B",
            str(Path(__file__).with_name("extraction_worker.py")),
            sysconfig.get_path("platlib"), kind, str(count)]
    output = execute(args, data, stop, timeout, WIRE_BYTES)
    if preview:
        if not output.startswith(b"\x89PNG\r\n\x1a\n"):
            raise IntakeError(422,"Source preview unavailable.")
        return bytes(output)
    return json.loads(output)


def snapshot(row):
    info = row.meta.public(now())
    if not row.body:
        return info
    pages = row.results
    supported = bool(pages) or row.kind == "pdf" or available()
    if row.outcome == "extracting":
        info["state"] = State.EXTRACTING.value
    info.update(extraction=row.outcome if supported else "ocr_required", can_extract=supported and row.attempts < ATTEMPTS
                and row.meta.state is State.VALIDATED and not row.job,
                read_pages=sum(bool(p.content) for p in pages),
                review_pages=len(pages), extraction_available=bool(pages))
    return info


def start(store, owner, key):
    with store.sessions.lock:
        if not store.live(owner):
            raise IntakeError(401, "Sign in again.")
        row = store.owned(owner, key)
        if not row.acknowledged or not row.body or row.meta.state is not State.VALIDATED or row.job:
            raise IntakeError(409, "Document is not available for extraction.")
        if row.kind != "pdf" and not available():
            raise IntakeError(415, "Image OCR is unavailable.")
        if row.attempts >= ATTEMPTS:
            raise IntakeError(409, "Retry limit reached. Delete and submit a new document.")
        active = row.meta.transition(State.EXTRACTING, now())
        stop = Event()
        if not store.slot.acquire(False):
            raise IntakeError(409, "Document worker busy. Try again shortly.")
        # Keep the immutable validated input for one retry. Attempts have separate transitions.
        row.job = stop
        row.attempts += 1
        row.outcome = "extracting"
        data = row.body
    try:
        try:
            pages = decode(active, run(data, row.kind, active.pages, stop))
            if all(p.quality == "failed" for p in pages):
                raise IntakeError(422, "No page could be read. Check image quality or PDF rendering.")
            problem = None
        except IntakeError as exc:
            from operations import record
            record("worker_failure" if exc.status != 422 else "resource_limit")
            problem = exc
        except Exception:
            problem = IntakeError(503, "Extraction failed. Try again.")
        with store.sessions.lock:
            if not store.live(owner):
                raise IntakeError(401, "Session expired.")
            if store.owned(owner, key) is not row or row.job is not stop:
                raise IntakeError(404, "Document unavailable.")
            if stop.is_set():
                active.transition(State.CANCELLED, now())
                row.outcome = "cancelled"
                raise IntakeError(409, "Extraction cancelled.")
            if problem:
                active.transition(State.FAILED, now(), failure=Failure.TIMEOUT if
                                  problem.status == 504 else Failure.EXTRACTION)
                row.outcome = "failed"
                raise problem
            row.meta = active.transition(State.REVIEW, now())
            row.results = pages
            if all(p.quality == "ocr_required" for p in pages):
                row.outcome = "ocr_required"
            elif any(p.quality in ("partial", "failed", "unreadable", "ocr_required") for p in pages):
                row.outcome = "partial"
            else:
                row.outcome = "review_required"
            return snapshot(row)
    finally:
        with store.sessions.lock:
            row.job = None
            store.slot.release()


def execute(args, data, stop, timeout, limit):
    # Random task workspace, never a user-controlled filename or working directory.
    try:
        with TemporaryDirectory(prefix="medinsight-") as directory:
            return exchange_limited(args, data, stop, timeout, limit, directory)
    except OSError:
        from operations import record
        record("worker_failure")
        raise IntakeError(503, "Private document worker unavailable.") from None


def exchange_limited(args, data, stop, timeout, limit, directory):
    env = {k:v for k,v in os.environ.items() if k.upper() in {"SYSTEMROOT", "WINDIR"}}
    env["OMP_THREAD_LIMIT"] = "1"
    env.update(TEMP=directory, TMP=directory, TMPDIR=directory)
    deadline = monotonic()+timeout
    if stop.is_set():
        raise IntakeError(409, "Extraction cancelled.")
    with subprocess.Popen(args, cwd=directory, close_fds=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, env=env,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as child:
        output = bytearray()

        def exchange():
            try:
                with child.stdin:
                    child.stdin.write(data)
                output.extend(child.stdout.read(limit+1))
            except (OSError, ValueError):
                return

        transfer = Thread(target=exchange, daemon=True)
        transfer.start()
        try:
            while transfer.is_alive() or child.poll() is None:
                if stop.wait(0.025):
                    raise IntakeError(409, "Extraction cancelled.")
                if monotonic() >= deadline:
                    raise IntakeError(504, "Extraction timed out.")
                if len(output) > limit:
                    raise IntakeError(422, "Extraction resource limit reached.")
        finally:
            if child.poll() is None:
                child.kill()
            child.wait()
            transfer.join()
    if child.returncode == 3 or len(output) > limit:
        raise IntakeError(422, "Extraction resource limit reached.")
    if child.returncode:
        raise IntakeError(503, "Extraction failed. Check the document and retry.")
    return bytes(output)

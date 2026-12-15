"""Explicit opt-in integration check. Run manually with two approved synthetic accounts."""
import os
from getpass import getpass, GetPassWarning
from warnings import simplefilter
from unittest import TestCase
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from auth_provider import AuthError, Supabase
from database.accounts import profile
from database.connection import engine, transaction
from database.history import History
from conversation import Conversation, advance


def stage(name):
    print("Hosted check - " + name, flush=True)


def run():
    stage("configuration")
    if os.getenv("MIGRATION_DATABASE_URL") or os.getenv("MEDINSIGHT_TEST_ACCOUNTS") != "approved":
        raise PermissionError()
    simplefilter("error", GetPassWarning)
    auth = Supabase(os.environ["SUPABASE_URL"].rstrip("/"), os.environ["SUPABASE_PUBLISHABLE_KEY"])
    os.environ["MEDINSIGHT_POOL_SIZE"] = "1"
    db = engine()
    active = []
    check = TestCase()
    try:
        print("Email and password input is hidden. Press Enter after each.", flush=True)
        for label in ("A", "B"):
            stage("authentication " + label)
            try:
                email = getpass(label+" synthetic email: ").strip()
                password = getpass("Password: ")
            except (GetPassWarning, EOFError, OSError):
                stage("secure terminal input unavailable")
                raise
            if not password or email.count("@") != 1 or any(c.isspace() for c in email):
                stage("invalid local input")
                raise ValueError()
            step = "password grant"
            try:
                tokens = auth.call("token?grant_type=password", dict(email=email, password=password))
                step = "identity verification"
                if not isinstance(tokens, dict) or not tokens.get("access_token"):
                    raise AuthError(reason="missing_access_token")
                # Revoke the test session even when subsequent identity checks fail.
                active.append(tokens)
                active[-1] = auth.verified(tokens)
            except AuthError as exc:
                status = f"HTTP {exc.http}" if exc.http else "no HTTP error status"
                stage(f"{label} {step} failed - {status} - {exc.reason}")
                raise
            except Exception:
                stage(f"{label} {step} failed - internal error")
                raise
            finally:
                del email, password
        stage("distinct identities")
        a, b = (u["uid"] for u in active)
        check.assertNotEqual(a, b)
        for owner, other in ((a,b), (b,a)):
            stage("profile access")
            profile(db, owner)
            if os.getenv("MEDINSIGHT_CLEANUP_CHECK") == "1":
                stage("earlier synthetic cleanup check")
                history = History(db, owner)
                count = sum(row.title == "Synthetic isolation check" for row in history.list_owned())
                print("Matching temporary threads:", count)
                continue
            with transaction(db, owner) as s:
                stage("profile isolation")
                trial = s.begin_nested()
                check.assertEqual(s.execute(text("UPDATE medinsight.profiles SET display_name='Synthetic check' "
                                               "WHERE id=:id"), {"id":owner}).rowcount, 1)
                trial.rollback()
                check.assertIsNone(s.scalar(text("SELECT id FROM medinsight.profiles WHERE id=:id"), {"id":other}))
                check.assertEqual(s.execute(text("UPDATE medinsight.profiles SET display_name=display_name "
                                               "WHERE id=:id"), {"id":other}).rowcount, 0)
            with transaction(db, owner) as s:
                try:
                    stage("consent isolation")
                    with s.begin_nested():
                        s.execute(text("INSERT INTO medinsight.consents(user_id,purpose,policy_version,granted) "
                                       "VALUES (:id,'health_memory','synthetic-test',false)"), {"id":other})
                        raise PermissionError("Unexpected cross-user grant")
                except DBAPIError as exc:
                    check.assertEqual(exc.orig.sqlstate, "42501")
            stage("pool identity cleanup")
            with db.connect() as c:
                check.assertFalse(c.scalar(text("SELECT current_setting('medinsight.owner',true)")))
                check.assertFalse(c.scalar(text("SELECT EXISTS(SELECT FROM medinsight.profiles)")))
            history = History(db, owner)
            stage("earlier synthetic cleanup check")
            if any(row.title == "Synthetic isolation check" for row in history.list_owned()):
                raise RuntimeError("Earlier synthetic thread needs owner review")
            stage("conversation creation")
            cid = history.create("Synthetic isolation check")
            step = "conversation append"
            try:
                stage(step)
                state = Conversation()
                reply, _ = advance(state, "I have chest pain")
                history.append(cid, 0, "synthetic", state, reply)
                step = "conversation restoration"
                stage(step)
                check.assertEqual(history.restore(cid)[1].floor, "emergency")
                step = "cross-user denial"
                stage(step)
                with check.assertRaises(LookupError):
                    History(db, other).restore(cid)
            except Exception:
                stage("failed during " + step)
                raise
            finally:
                stage("temporary cleanup")
                history.delete(cid)
                check.assertFalse(any(row.id == cid for row in history.list_owned()))
                stage("cleanup verified")
    finally:
        db.dispose()
        failed = False
        for user in active:
            try:
                auth.call("logout?scope=local", token=user["access_token"])
            except Exception:
                print("Provider logout failed")
                failed = True
        if failed:
            raise RuntimeError("Logout failed")


if __name__ == "__main__":
    try:
        run()
    except Exception:
        raise SystemExit("Hosted check failed. Review failure stages and verify cleanup.") from None
    if os.getenv("MEDINSIGHT_CLEANUP_CHECK") == "1":
        print("Inspection complete. No conversations changed.")
    else:
        print("Restricted hosted profile and conversation checks passed.")

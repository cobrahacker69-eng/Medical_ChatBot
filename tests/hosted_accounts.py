"""Explicit opt-in integration check. Run manually with two approved synthetic accounts."""
import os
from getpass import getpass, GetPassWarning
from warnings import simplefilter
from unittest import TestCase
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from auth_provider import Supabase
from database.accounts import profile
from database.connection import engine, transaction
from database.history import History
from conversation import Conversation, advance


def run():
    if os.getenv("MIGRATION_DATABASE_URL") or os.getenv("MEDINSIGHT_TEST_ACCOUNTS") != "approved":
        raise PermissionError()
    simplefilter("error", GetPassWarning)
    auth = Supabase(os.environ["SUPABASE_URL"].rstrip("/"), os.environ["SUPABASE_PUBLISHABLE_KEY"])
    os.environ["MEDINSIGHT_POOL_SIZE"] = "1"
    db = engine()
    active = []
    check = TestCase()
    try:
        for label in ("A", "B"):
            tokens = auth.call("token?grant_type=password",
                               dict(email=getpass(label+" synthetic email: "), password=getpass("Password: ")))
            active.append(auth.verified(tokens))
        a, b = (u["uid"] for u in active)
        check.assertNotEqual(a, b)
        for owner, other in ((a,b), (b,a)):
            profile(db, owner)
            with transaction(db, owner) as s:
                trial = s.begin_nested()
                check.assertEqual(s.execute(text("UPDATE medinsight.profiles SET display_name='Synthetic check' "
                                               "WHERE id=:id"), {"id":owner}).rowcount, 1)
                trial.rollback()
                check.assertIsNone(s.scalar(text("SELECT id FROM medinsight.profiles WHERE id=:id"), {"id":other}))
                check.assertEqual(s.execute(text("UPDATE medinsight.profiles SET display_name=display_name "
                                               "WHERE id=:id"), {"id":other}).rowcount, 0)
            with transaction(db, owner) as s:
                try:
                    with s.begin_nested():
                        s.execute(text("INSERT INTO medinsight.consents(user_id,purpose,policy_version,granted) "
                                       "VALUES (:id,'health_memory','synthetic-test',false)"), {"id":other})
                        raise PermissionError("Unexpected cross-user grant")
                except DBAPIError as exc:
                    check.assertEqual(exc.orig.sqlstate, "42501")
            with db.connect() as c:
                check.assertFalse(c.scalar(text("SELECT current_setting('medinsight.owner',true)")))
                check.assertFalse(c.scalar(text("SELECT EXISTS(SELECT FROM medinsight.profiles)")))
            history = History(db, owner)
            cid = history.create("Synthetic isolation check")
            try:
                state = Conversation()
                reply, _ = advance(state, "I have chest pain")
                history.append(cid, 0, "synthetic", state, reply)
                check.assertEqual(history.restore(cid)[1].floor, "emergency")
                with check.assertRaises(LookupError):
                    History(db, other).restore(cid)
            finally:
                history.delete(cid)
    finally:
        db.dispose()
        for user in active:
            auth.call("logout?scope=local", token=user["access_token"])


if __name__ == "__main__":
    try:
        run()
    except Exception:
        raise SystemExit("Check inconclusive. Verify test account access and review synthetic cleanup.") from None
    print("Restricted hosted profile and conversation checks passed.")

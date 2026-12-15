"""Profile and consent operations for provider-verified subjects only."""
from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert

from .connection import transaction
from .models import Profile, Consent

POLICY = "demo-1"
OPTIONS = ("external_ai", "chat_retention", "health_memory")


def profile(db, uid, *, initial=None, name=None, choices=None, notice=False):
    with transaction(db, uid) as s:
        if initial:
            s.execute(insert(Profile).values(id=uid, display_name=initial).on_conflict_do_nothing())
        row = s.scalar(select(Profile).filter_by(id=uid).with_for_update())
        if not row:
            raise LookupError()
        if name:
            row.display_name, row.updated_at = name, func.now()
        events = s.scalars(select(Consent).filter_by(user_id=uid, policy_version=POLICY)
                           .order_by(Consent.recorded_at.desc(), Consent.id))
        current = {}
        for event in events:
            current.setdefault(event.purpose, event.granted)
        updates = {k: bool(choices.get(k)) for k in OPTIONS} if choices is not None else {}
        if notice:
            updates["privacy_notice"] = True
        for key, granted in updates.items():
            if current.get(key) != granted:
                s.add(Consent(user_id=uid, purpose=key, granted=granted, policy_version=POLICY))
                current[key] = granted
        return dict(name=row.display_name, created=row.created_at.date(), choices=current)

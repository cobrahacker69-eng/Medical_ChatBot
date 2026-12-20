"""Synthetic workspace repository. The caller supplies a provider-verified UUID."""
from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select, delete, func

from complaint import FIELDS
from conversation import Conversation, URGENCY_RANK
from .history import History, Chat, Context, Message
from .models import Profile, Consent, HealthProfile

VERSION = "synthetic-5"
SAVE = "chat_retention"
MEM = "health_memory"
KEYS = (*FIELDS, "active_id", "archived", "events", "transcript", "safety",
        "assessment", "assessments", "turn_kind")


def snapshot(state):
    def pack(value):
        if isinstance(value, (set, list, tuple)):
            return [pack(v) for v in value]
        if isinstance(value, dict):
            return {str(k): pack(v) for k, v in value.items()}
        return value
    return {k: pack(getattr(state, k)) for k in KEYS}


def unpack(data):
    fields = {k: data[k] for k in KEYS}
    for k in ("archived", "safety"):
        fields[k] = {int(i): v for i, v in fields[k].items()}
    for record in [fields, *fields["archived"].values()]:
        for key in ("asked", "shared", "answered"):
            record[key] = set(record[key])
    return Conversation(**fields)


class Workspace(History):
    @contextmanager
    def access(self, purpose=None):
        with self._session() as s:
            if not s.scalar(select(Profile).filter_by(id=self.owner).with_for_update()):
                raise PermissionError()
            grants = {}
            for key in (SAVE, MEM):
                grants[key] = None
                event = s.scalar(select(Consent).filter_by(
                    user_id=self.owner, purpose=key, policy_version=VERSION)
                    .order_by(Consent.recorded_at.desc(), Consent.id.desc()).limit(1))
                if event and event.granted:
                    grants[key] = event.id
            if purpose and not grants[purpose]:
                raise PermissionError()
            yield s, grants

    def create(self, title="New chat"):
        with self.access(SAVE) as (s, _):
            row = Chat(user_id=self.owner, title=title)
            s.add(row)
            s.flush()
            s.add(Context(user_id=self.owner, conversation_id=row.id,
                          memory=snapshot(Conversation()), urgency_floor="undetermined",
                          reasons=[], state_version=2))
            return row.id

    def page(self, query="", offset=0):
        with self.access(SAVE) as (s, _):
            return self.recent(s, query, offset, 11)

    def recent(self, s, query, offset, limit):
        stmt = select(Chat).filter_by(user_id=self.owner)
        if query:
            stmt = stmt.where(Chat.title.icontains(query, autoescape=True))
        return list(s.scalars(stmt.order_by(Chat.updated_at.desc(), Chat.id)
                              .offset(offset).limit(limit)))

    def rename(self, cid, title):
        with self.access(SAVE) as (s, _):
            self._chat(s, cid).title = title

    def restore(self, cid):
        with self.access(SAVE) as (s, grants):
            chat = self._chat(s, cid)
            ctx = s.get(Context, cid)
            if not ctx or ctx.state_version != 2 or chat.revision > 16:
                raise ValueError()
            state = unpack(ctx.memory)
            state.title = chat.title
            state.grant = grants[SAVE]
            rows = s.scalars(select(Message).filter_by(user_id=self.owner, conversation_id=cid)
                             .order_by(Message.sequence_number).limit(33))
            state.request_ids = set()
            for i, row in enumerate(rows, 1):
                if row.sequence_number != i or row.role != ("user" if i % 2 else "assistant"):
                    raise ValueError()
                if i % 2:
                    state.request_ids.add(row.request_id)
                    state.last_id, state.last_input = row.request_id, row.content
                    state.messages.append(dict(role="user", text=row.content))
                else:
                    if row.request_id != state.last_id or not row.structured_response:
                        raise ValueError()
                    state.last_reply = row.structured_response
                    state.messages.append(dict(role="assistant", reply=state.last_reply,
                                               date=row.created_at.isoformat()))
            if len(state.messages) != 2 * chat.revision or len(state.transcript) != chat.revision:
                raise ValueError()
            return chat.revision, state

    def append(self, cid, expected, request_id, state, reply):
        with self.access(SAVE) as (s, grants):
            chat = self._chat(s, cid)
            if (state.grant != grants[SAVE] or chat.revision != expected
                    or len(state.transcript) != expected + 1 or reply["level"] not in URGENCY_RANK
                    or s.scalar(select(Message.id).filter_by(conversation_id=cid, request_id=request_id))):
                raise ValueError()
            ctx = s.get(Context, cid)
            common = dict(user_id=self.owner, conversation_id=cid, request_id=request_id)
            s.add(Message(**common, sequence_number=2*expected+1, role="user",
                          content=state.last_input, source_references=[]))
            s.add(Message(**common, sequence_number=2*expected+2, role="assistant",
                          content=reply.get("answer", ""), structured_response=reply,
                          source_references=reply.get("sources", []), provider_mode=reply.get("mode")))
            ctx.memory = snapshot(state)
            ctx.urgency_floor = max((ctx.urgency_floor, state.floor, reply["level"]), key=URGENCY_RANK.get)
            ctx.reasons = state.reasons
            ctx.updated_at = chat.updated_at = func.clock_timestamp()
            chat.revision += 1
            return chat.revision

    def clear(self):
        with self.access() as (s, _):
            s.execute(delete(Chat).filter_by(user_id=self.owner))

    def decide(self, purpose, granted):
        if purpose not in (SAVE, MEM) or type(granted) is not bool:
            raise ValueError()
        with self.access() as (s, grants):
            if bool(grants[purpose]) != granted:
                s.add(Consent(user_id=self.owner, purpose=purpose, granted=granted,
                              policy_version=VERSION))
            if not granted:
                s.execute(delete(Chat if purpose == SAVE else HealthProfile)
                          .filter_by(user_id=self.owner))

    def health(self):
        with self.access(MEM) as (s, _):
            return s.get(HealthProfile, self.owner)

    def change(self, group, values, record_id="", remove=False):
        if group not in ("personal", "allergies", "conditions", "medications"):
            raise ValueError()
        with self.access(MEM) as (s, _):
            row = s.get(HealthProfile, self.owner)
            if row is None:
                row = HealthProfile(user_id=self.owner)
                s.add(row)
            else:
                row.updated_at = func.clock_timestamp()
            if group == "personal":
                row.age_group, row.preference = values["age"], values["preference"]
                return
            entries = getattr(row, group) or []
            remaining = [v for v in entries if v["id"] != record_id]
            if record_id and len(remaining) == len(entries):
                raise LookupError()
            if remove and not record_id:
                raise ValueError()
            if not remove:
                if len(remaining) >= 25:
                    raise ValueError()
                remaining.append(dict(values, id=record_id or str(uuid4()),
                                      updated=datetime.now(timezone.utc).isoformat()))
            setattr(row, group, remaining)

    def forget(self):
        with self.access() as (s, _):
            s.execute(delete(HealthProfile).filter_by(user_id=self.owner))

    def timeline(self, date, chat, offset):
        from datetime import timedelta
        with self.access(SAVE) as (s, _):
            stmt = select(Message, Chat.title).join(Chat, Chat.id == Message.conversation_id).where(
                Chat.user_id == self.owner, Message.user_id == self.owner, Message.role == "assistant")
            if date:
                stmt = stmt.where(Message.created_at >= date, Message.created_at < date+timedelta(days=1))
            if chat:
                stmt = stmt.where(Chat.id == chat)
            return s.execute(stmt.order_by(Message.created_at.desc(), Message.id)
                             .offset(offset).limit(11)).all()

    def export(self):
        with self.access() as (s, grants):
            def rows(model, order):
                stmt = select(model).filter_by(user_id=self.owner).order_by(order)
                for row in s.scalars(stmt.execution_options(yield_per=50)):
                    yield {c.name: getattr(row, c.name) for c in model.__table__.columns
                           if c.name != "user_id"}
            yield "account", dict(name=s.get(Profile, self.owner).display_name)
            for model, order, allowed in ((Consent, Consent.recorded_at, True),
                                          (HealthProfile, HealthProfile.updated_at, grants[MEM]),
                                          (Chat, Chat.id, grants[SAVE]),
                                          (Message, Message.created_at, grants[SAVE])):
                if allowed:
                    for row in rows(model, order):
                        yield model.__tablename__, row

    def purge(self):
        with self.access() as (s, _):
            for model in (Chat, HealthProfile):
                s.execute(delete(model).filter_by(user_id=self.owner))

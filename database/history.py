"""Trusted server-only adapter. No Flask routes or guest import path."""
from sqlalchemy import select, func

from conversation import Conversation, URGENCY_RANK
from .connection import transaction
from .models import Context, ConversationRow as Chat, Message


def memory(state):
    # Turns and last reply come from the transcript. Locks and TTL start fresh.
    return dict(details=state.details, topics=state.topics, asked=sorted(state.asked),
                pending=state.pending, mode=state.mode, shared=sorted(state.shared))


class History:
    def __init__(self, db, verified_owner):
        self.db = db
        self.owner = verified_owner

    def _session(self):
        return transaction(self.db, self.owner)

    def _chat(self, session, cid):
        row = session.scalar(select(Chat).filter_by(id=cid, user_id=self.owner).with_for_update())
        if row is None:
            raise LookupError("Conversation unavailable")
        return row

    def create(self, title="New chat"):
        with self._session() as s:
            chat = Chat(user_id=self.owner, title=title)
            s.add(chat)
            s.flush()
            s.add(Context(user_id=self.owner, conversation_id=chat.id, memory=memory(Conversation()),
                          urgency_floor="undetermined", reasons=[], state_version=1))
            return chat.id

    def list_owned(self):
        with self._session() as s:
            return s.execute(select(Chat.id, Chat.title, Chat.updated_at).filter_by(user_id=self.owner)
                             .order_by(Chat.updated_at.desc(), Chat.id)).all()

    def rename(self, cid, title):
        with self._session() as s:
            chat = self._chat(s, cid)
            chat.title, chat.updated_at = title, func.now()

    def delete(self, cid):
        with self._session() as s:
            s.delete(self._chat(s, cid))

    def restore(self, cid):
        with self._session() as s:
            chat = self._chat(s, cid)
            ctx = s.get(Context, cid)
            if not ctx or ctx.state_version != 1:
                raise ValueError("Unsupported conversation state")
            data = dict(ctx.memory)
            for k in ("asked", "shared"):
                data[k] = set(data[k])
            state = Conversation(title=chat.title, created=chat.created_at, updated=chat.updated_at,
                                 floor=ctx.urgency_floor, reasons=ctx.reasons, **data)
            for i, row in enumerate(s.scalars(select(Message).filter_by(conversation_id=cid)
                                              .order_by(Message.sequence_number)), 1):
                if row.sequence_number != i or row.role != ("user" if i % 2 else "assistant"):
                    raise ValueError("Invalid transcript")
                if row.role == "user":
                    state.messages.append(dict(role="user", text=row.content))
                    state.turns.append(row.content)
                    state.last_id, state.last_input = row.request_id, row.content
                else:
                    if row.request_id != state.last_id:
                        raise ValueError("Incomplete turn")
                    state.last_reply = row.structured_response
                    state.messages.append(dict(role="assistant", reply=state.last_reply))
                    if state.last_reply.get("level") == "emergency" and state.floor != "emergency":
                        raise ValueError("Emergency state inconsistent")
            if len(state.messages) != 2 * chat.revision:
                raise ValueError("Incomplete transcript")
            return chat.revision, state

    def append(self, cid, expected, request_id, state, reply):
        """Commit both messages and their resulting memory together after inference."""
        with self._session() as s:
            chat = self._chat(s, cid)
            if chat.revision != expected or len(state.turns) != expected + 1:
                raise ValueError("Stale turn")
            if s.scalar(select(Message.id).filter_by(conversation_id=cid, request_id=request_id)):
                raise ValueError("Duplicate request")
            ctx = s.get(Context, cid)
            if (ctx.state_version != 1 or URGENCY_RANK[state.floor] < URGENCY_RANK[ctx.urgency_floor]
                    or (reply.get("level") == "emergency") != (state.floor == "emergency")):
                raise ValueError("Inconsistent safety state")
            common = dict(user_id=self.owner, conversation_id=cid, request_id=request_id)
            s.add(Message(**common, sequence_number=2*expected+1, role="user",
                          content=state.turns[-1], source_references=[]))
            s.add(Message(**common, sequence_number=2*expected+2, role="assistant",
                          content=reply.get("answer", ""), structured_response=reply,
                          source_references=reply.get("sources", []), provider_mode=reply.get("mode")))
            ctx.memory, ctx.urgency_floor, ctx.reasons = memory(state), state.floor, state.reasons
            ctx.updated_at = chat.updated_at = func.now()
            chat.revision += 1
            return chat.revision

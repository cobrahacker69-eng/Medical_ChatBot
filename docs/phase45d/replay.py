"""Replay captured synthetic browser turns against the offline guest endpoint."""
import json
import sys
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from app import app
from chat import Chats
from evidence import LocalReferences
from tests import form_client


def replay():
    records = json.loads((HERE / "conversations.json").read_text(encoding="utf8"))
    with patch.dict(app.extensions, ai=None, references=LocalReferences(), chats=Chats()), \
            patch.dict(app.config, AI="off"), patch("socket.socket.connect", side_effect=AssertionError):
        for name, turns in records.items():
            client = form_client(app)
            cid = client.post("/api/new", json={}).json["id"]
            for index, turn in enumerate(turns):
                response = client.post("/api/chat", json=dict(conversation=cid, turn=index,
                                       id=str(uuid4()), message=turn["input"]))
                assert response.status_code == 200, name
                reply = response.json
                assert [s["url"] for s in reply["sources"]] == turn["links"], name
                if name == "emergency":
                    assert reply["level"] == "emergency" and not reply["question"]
                for part in [reply.get("guidance"), *reply.get("education", []), reply["action"], reply["question"]]:
                    assert not part or part in turn["rendered"], name
                print(name, reply["level"], len(turn["links"]))


if __name__ == "__main__":
    replay()

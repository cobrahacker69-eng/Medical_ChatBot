"""Loopback browser exercise with two disposable synthetic provider identities."""
import base64
import json
import logging
import os
from pathlib import Path
import subprocess
from threading import Thread
from unittest.mock import patch
from uuid import uuid4

from werkzeug.serving import make_server

from tests.test_phase6b import app, image, pdf, Fixture, fake_profile, Window


class Accounts(Fixture):
    users = {mail: uuid4() for mail in ("a@example.org", "b@example.org")}

    def call(self, path, body=None, token=None, method="POST"):
        if path == "token?grant_type=password":
            assert body["password"] == "synthetic fixture"
            return {"access_token": body["email"]}
        return super().call(path, body, token, method)

    def verified(self, tokens):
        identity = super().verified(tokens)
        mail = tokens["access_token"]
        identity.update(uid=self.users[mail], email=mail, access_token=mail)
        return identity


def run():
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    out = Path("docs/phase6/phase6b")
    env = {k:v for k,v in os.environ.items() if k.upper() in
           {"PATH","SYSTEMROOT","COMSPEC","TEMP","TMP","USERPROFILE","LOCALAPPDATA","WINDIR"}}
    bodies = json.dumps([base64.b64encode(b).decode() for b in (image(), pdf(), image("JPEG"))])
    with patch("accounts.profile", side_effect=fake_profile), patch.dict(
            app.extensions, auth=Accounts(), requests=Window(500), auth_limit=Window(100), ai=None):
        server = make_server("127.0.0.1", 0, app, threaded=True)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for mode in ("standard", "expiry"):
                if mode == "expiry":
                    app.extensions["documents"].ttl = 12
                subprocess.run(["node", str(out/"intake.cjs"), str(server.server_port), mode],
                               env=env, input=bodies, text=True, check=True, timeout=300)
                assert not app.extensions["documents"].records
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == "__main__":
    run()

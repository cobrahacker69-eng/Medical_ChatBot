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
from tests.reading_fixtures import PAGES, report, photo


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
    env["MEDINSIGHT_PHASE6C1"] = "1"
    def encode(*bodies):
        return json.dumps([base64.b64encode(b).decode() for b in bodies])
    bodies = encode(image(), pdf(), image("JPEG"))
    samples = encode(report(PAGES,(4,5),(4,)), photo(), photo("JPEG", rotate=True),
                     report(("",)*6,range(1,7)), report(("Long fictional text "*500,)), photo("JPEG",small=True), report(("??? Missing",)), image(size=(320,160)))
    with patch("accounts.profile", side_effect=fake_profile), patch.dict(
            app.extensions, auth=Accounts(), requests=Window(500), auth_limit=Window(100), ai=None):
        server = make_server("127.0.0.1", 0, app, threaded=True)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            import sys
            modes = [] if "--reader-only" in sys.argv else [("standard",1200),("expiry",20)]
            for mode,ttl in modes + [("reader",1200),("expire-reader",18)]:
                app.extensions["documents"].ttl = ttl
                reader = "reader" in mode
                path = out.parent/"phase6c1"/"reader.cjs" if reader else out/"intake.cjs"
                subprocess.run(["node", str(path), str(server.server_port), mode],
                               env=env, input=samples if reader else bodies, text=True, check=True, timeout=300)
                assert not app.extensions["documents"].records
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == "__main__":
    run()

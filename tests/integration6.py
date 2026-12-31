"""Isolated loopback browser review. Synthetic provider only."""
import sys
from tests.documents_browser import (app, Accounts, fake_profile, Window, patch,
    Thread, make_server, subprocess, logging)

logging.getLogger("werkzeug").setLevel(logging.ERROR)
with patch("accounts.profile", side_effect=fake_profile), patch.dict(
        app.extensions, auth=Accounts(), requests=Window(900), auth_limit=Window(100), ai=None):
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        subprocess.run(["node", "tests/integration6.cjs", str(server.server_port), sys.argv[1]], check=True)
    finally:
        server.shutdown()
        server.server_close()
        thread.join()

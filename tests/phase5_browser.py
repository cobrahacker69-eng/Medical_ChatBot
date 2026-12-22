"""Serve only the synthetic app passed by tests.workspace_pg."""
import logging
import os
import subprocess
from pathlib import Path
from threading import Thread
from unittest.mock import patch

from werkzeug.serving import make_server
from database.connection import DatabaseUnavailable


def inspect(app):
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        chrome = Path(os.environ["LOCALAPPDATA"]) / "ms-playwright/chromium-1259/chrome-win64/chrome.exe"
        env = {k:v for k,v in os.environ.items() if k.upper() in
               {"PATH","SYSTEMROOT","COMSPEC","TEMP","TMP","USERPROFILE","LOCALAPPDATA","WINDIR"}}
        def check(mode):
            subprocess.run(["node", "docs/phase5/browser.cjs",
                            f"http://127.0.0.1:{server.server_port}", str(chrome), mode],
                           env=env, check=True, timeout=600)
        import sys
        if "--actions-only" in sys.argv:
            env["MEDINSIGHT_ACTIONS_ONLY"]="1"
        if "--phase5y" in sys.argv:
            env["MEDINSIGHT_PHASE5Y"]="1"
        if "--phase6c1" in sys.argv:
            env["MEDINSIGHT_PHASE6C1"]="1"
            sys.argv.append("--phase6c")
        if "--phase6c" in sys.argv:
            env["MEDINSIGHT_PHASE6C"]="1"
        if "--phase6b" in sys.argv or "--phase6c" in sys.argv:
            env["MEDINSIGHT_PHASE6B"]="1"
        if "--phase6a" in sys.argv or "MEDINSIGHT_PHASE6B" in env:
            env["MEDINSIGHT_PHASE6A"]="1"
        if "--phase5x" in sys.argv or "MEDINSIGHT_PHASE6A" in env or ("--phase5y" in sys.argv and "--persistence-only" not in sys.argv):
            with patch.dict(app.extensions, synthetic_db=None):
                subprocess.run(["node", "docs/phase5x/browser.cjs",
                                f"http://127.0.0.1:{server.server_port}", "standard"],
                               env=env, check=True, timeout=600)
            subprocess.run(["node", "docs/phase5x/browser.cjs",
                            f"http://127.0.0.1:{server.server_port}", "member"],
                           env=env, check=True, timeout=600)
        check("flows")
        with patch("workspace.Workspace.page", side_effect=DatabaseUnavailable()):
            check("offline")
    finally:
        server.shutdown()
        server.server_close()
        thread.join()

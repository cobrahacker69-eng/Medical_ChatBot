"""Replay Phase 6 workflow and Phase 9 themes. Redirect evidence only."""
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

out = Path("docs/phase10")
(out/"screens").mkdir(exist_ok=True)
write = Path.write_text


def redirect(path, text, *args, **kwargs):
    if path.name.endswith("-browser.cjs"):
        text = text.replace("docs/phase6/final", "docs/phase10")
        assert "docs/phase10" in text
    return write(path, text, *args, **kwargs)


if sys.argv[1] == "themes":
    import subprocess
    import tempfile
    original = subprocess.run
    with tempfile.TemporaryDirectory(dir="tests") as temp:
        script = Path(temp)/"matrix.cjs"
        code = Path("tests/phase9.cjs").read_text(encoding="utf8")
        script.write_text(code.replace("../.venv/", "../../.venv/").replace(
            "docs/phase9/", "docs/phase10/themes-"), encoding="utf8")

        def run(cmd, **kw):
            return original([cmd[0], str(script), *cmd[2:]], **kw)

        with patch.object(subprocess, "run", run):
            runpy.run_module("tests.phase9_browser", run_name="__main__")
else:
    with patch.object(Path, "write_text", redirect):
        runpy.run_module("tests.final_replay", run_name="__main__")

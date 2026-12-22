"""Replay unchanged browser cases with only evidence destinations redirected."""
from pathlib import Path
import subprocess
import sys
import os
from tempfile import TemporaryDirectory
from unittest.mock import patch

OUT=Path("docs/phase6/phase6c2").resolve()
SOURCES=("docs/phase5/browser.cjs","docs/phase5x/browser.cjs",
         "docs/phase6/phase6b/intake.cjs","docs/phase6/phase6c1/reader.cjs")


def run(mode):
    original=subprocess.run
    with TemporaryDirectory(dir=".venv/phase6c2-eval") as tmp:
        scripts={}
        for i,path in enumerate(SOURCES):
            script=Path(tmp)/f"{i}-browser.cjs"
            code=Path(path).read_text(encoding="utf8")
            code=code.replace('require("../../.venv/','require("../../../.venv/')
            if i<3:
                code=code.replace('"/../phase6/phase6c1"','"/../../../docs/phase6/phase6c2"')
                code=code.replace('"/../phase6c1"','"/../../../docs/phase6/phase6c2"')
            else:
                code=code.replace('__dirname+', '__dirname+"/../../../docs/phase6/phase6c2"+')
            assert 'phase6c2' in code
            script.write_text(code,encoding="utf8")
            scripts[Path(path).resolve()]=str(script)
        def redirect(args,*a,**kw):
            if isinstance(args,list) and args[0]=="node":
                args=["node",scripts[Path(args[1]).resolve()],*args[2:]]
                kw["env"]["MEDINSIGHT_PHASE6C1"]="1"
            return original(args,*a,**kw)
        with patch("subprocess.run",redirect):
            if mode=="reader":
                from tests.documents_browser import run as reader
                reader()
            elif mode=="pg":
                from tests.workspace_pg import verify,run as cluster
                sys.argv.extend(["--browser","--phase6c1"])
                with patch("tests.postgres_cases.verify",verify):
                    cluster()
            elif mode=="live":
                for name in ("auth","guest","flows"):
                    redirect(["node",SOURCES[1],"http://127.0.0.1:5000",name],
                             env=dict(os.environ,MEDINSIGHT_PHASE6A="1",MEDINSIGHT_PHASE6C="1"),check=True)


if __name__=="__main__":
    run(sys.argv[1])

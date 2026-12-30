"""Keep checkpoints immutable while exercising their browser and medical cases."""
from pathlib import Path
from unittest.mock import patch
import sys
from tests import reconstruction_replay as previous
OUT=Path("docs/phase6x/checks")

if __name__=="__main__":
    previous.OUT=OUT
    write=Path.write_text
    def redirect(path,text,*args,**kw):
        if path.name.endswith("-browser.cjs"):
            text=text.replace("docs/phase6/phase6d2a","docs/phase6x/checks")
            assert "docs/phase6x/checks" in text
            if path.name == "3-browser.cjs":
                marker = '  if(mode==="expire-reader"){'
                ready = '  await p.waitForFunction(()=>document.querySelector("#doc-list").innerText.includes("No temporary"));'
                text = text.replace(marker, ready+"\n"+marker)
        return write(path,text,*args,**kw)
    with patch.object(Path,"write_text",redirect):
        previous.run(sys.argv[1])

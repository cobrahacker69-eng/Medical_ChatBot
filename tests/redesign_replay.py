"""Keep checkpoints immutable while exercising their browser and medical cases."""
from pathlib import Path
from unittest.mock import patch
import sys
from tests import reconstruction_replay as previous
OUT=Path("docs/phase6x1/checks")

if __name__=="__main__":
    previous.OUT=OUT
    write=Path.write_text
    def redirect(path,text,*args,**kw):
        if path.name.endswith("-browser.cjs"):
            text=text.replace("docs/phase6/phase6d2a","docs/phase6x1/checks")
            assert "docs/phase6x1/checks" in text
            text=text.replace('await p.selectOption("#theme","dark");', 'await p.click("[data-mode=dark]");')
            text=text.replace('await p.selectOption("#theme",dark?"dark":"light");', 'await p.click(dark?"[data-mode=dark]":"[data-mode=light]");')
            if path.name == "1-browser.cjs":
                text=text.replace('await p.locator("[data-chat]").first().click();','await p.locator(".recents [data-chat]").first().click();')
                text=text.replace('.shortcut[href=', '.hub a[href=')
                text=text.replace('.hero [data-new-saved]', '.recents [data-new-saved]')
                text=text.replace('.hero [data-temporary]', '.recents [data-temporary]')
            if path.name == "3-browser.cjs":
                marker = '  if(mode==="expire-reader"){'
                ready = '  await p.waitForFunction(()=>document.querySelector("#doc-list").innerText.includes("No temporary"));'
                text = text.replace(marker, ready+"\n"+marker)
        return write(path,text,*args,**kw)
    with patch.object(Path,"write_text",redirect):
        previous.run(sys.argv[1])

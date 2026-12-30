"""Keep checkpoints immutable while exercising their browser and medical cases."""
from pathlib import Path
from unittest.mock import patch
import sys
from tests import reconstruction_replay as previous
OUT=Path("docs/holistic/checks")

if __name__=="__main__":
    previous.OUT=OUT
    write=Path.write_text
    def redirect(path,text,*args,**kw):
        if path.name.endswith("-browser.cjs"):
            text=text.replace("docs/phase6/phase6d2a","docs/holistic/checks")
            assert "docs/holistic/checks" in text
            text=text.replace('await p.selectOption("#theme","dark");', 'await p.click("[data-mode=dark]");')
            text=text.replace('await p.selectOption("#theme",dark?"dark":"light");', 'await p.click(dark?"[data-mode=dark]":"[data-mode=light]");')
            if path.name == "2-browser.cjs":
                text=text.replace('line.includes("intake.cjs")','line.includes("browser.cjs")')
            if path.name == "1-browser.cjs":
                text=text.replace('await p.locator("[data-chat]").first().click();','await p.locator(".recents [data-chat]").first().click();')
                text=text.replace('for(const chip of await p.locator(".chip").all()){','await p.click(".context-tools summary"); for(const chip of await p.locator(".chip").all()){')
                text=text.replace('await p.selectOption("#kind","medical_clinic");','await p.click(".facility-tabs button:last-child");')
                # A visible textarea can precede deferred chat initialization and restore.
                text=text.replace('await p.fill("#message","I have chest pressure");', 'await p.waitForLoadState("load"); await p.waitForSelector("#new:enabled"); await p.fill("#message","I have chest pressure"); await p.waitForSelector("#send:enabled");')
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

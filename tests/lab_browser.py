"""Redirect the existing loopback regressions and append structured review checks."""
from pathlib import Path
import sys
from unittest.mock import patch
from tests import ocr_lab_regression as replay

OUT=Path("docs/phase6/phase6d")
EXTRA="\nMismatch | 2 | g/dL | 1-3 | H\nTest | Result | Unit | Reference | Flag\nHb | 12.50 | g/dL | 10-16 | H\nUnknown | 2 | | |\nALT 2 3 U/L"


def main(mode):
    (OUT/"screens").mkdir(parents=True,exist_ok=True)
    original=Path.read_text
    def source(path,*args,**kw):
        code=original(path,*args,**kw)
        if path.as_posix() in replay.SOURCES:
            if path.name=="reader.cjs":
                code=code.replace('l.includes("reader.cjs")','l.includes("-browser.cjs")')
                code=code.replace('    const response=p.waitForResponse', '    console.log("upload",ext,mode); const response=p.waitForResponse')
                code=code.replace('    await p.goto(base+"/sign-in");','    p.on("response",r=>{if(r.url().startsWith(api)) console.log("document",r.status());}); await p.goto(base+"/sign-in");')
                code=code.replace('    await p.focus("#doc-next");', (OUT/"checks.cjs").read_text(encoding="utf8")+'\n    await checkLabReview();\n    await p.focus("#doc-next");')
                code=code.replace('    await other.close();','    assert.equal((await other.request.get(api+"/labs",{headers:h})).status(),404);\n    await other.close();')
                code=code.replace('    await read("image");','    await read("image"); await p.click("#doc-results"); await p.getByText("Generate candidates").click(); await p.waitForSelector("#lab-count");')
                code=code.replace('    log.expired=true;', '    assert.ok([404,410].includes((await p.request.get(api+"/labs",{headers:headers(id)})).status())); log.expired=true;')
                code=code.replace("    log.logout=true;",'    assert.equal((await p.request.get(api+"/labs",{headers:headers(pending)})).status(),401); log.logout=true;')
        return code
    write=Path.write_text
    def save(path,text,*a,**kw):
        if path.name.endswith("-browser.cjs"):
            text=text.replace("docs/phase6/phase6c2","docs/phase6/phase6d")
            assert "docs/phase6/phase6d" in text
        return write(path,text,*a,**kw)
    with patch.object(Path,"read_text",source),patch.object(Path,"write_text",save):
        if mode=="reader":
            from tests import documents_browser as browser
            pages=browser.PAGES
            with patch.object(browser,"PAGES",(pages[0]+EXTRA,*pages[1:])):
                replay.run(mode)
        else:
            replay.run(mode)


if __name__=="__main__":
    main(sys.argv[1])

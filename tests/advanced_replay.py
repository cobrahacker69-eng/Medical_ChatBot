"""Redirect historical checks into the new phase without modifying their files."""
import sys
from pathlib import Path
from unittest.mock import patch
from tests import lab_browser, lab_evaluation
from tests.ocr_frozen import OUT


def run(mode):
    if mode=="medical":
        import runpy
        class Target:
            parent=Path("docs")
            def __truediv__(self,name):
                return (root if name.endswith(".txt") else OUT)/name
        for phase,name in [("phase45b","evaluate"),("phase45e","measure"),("phase45f","run")]:
            root=Path("docs")/phase
            fn=runpy.run_path(str(root/"evaluate.py"))[name]
            fn.__globals__["HERE"]=Target()
            if name=="run":
                fn("safety0")
            else:
                fn()
        return
    if mode=="legacy":
        lab_evaluation.OUT=OUT
        lab_evaluation.evaluate()
        return
    if mode=="preview":
        from tests import documents_browser as browser
        from tests.ocr_matrix import picture
        from tests.ocr_frozen import fixtures
        sample=picture(fixtures()[2]["rows"],"png")
        original=Path.read_text
        def preview(path,*args,**kwargs):
            text=original(path,*args,**kwargs)
            if path.name=="reader.cjs":
                text=text.split('  if(mode==="expire-reader")')[0]+(OUT/"preview.cjs").read_text(encoding="utf8")
            return text
        sys.argv.append("--reader-only")
        with patch.object(Path,"read_text",preview),patch.object(browser,"photo",return_value=sample):
            write=Path.write_text
            def destination(path,text,*args,**kw):
                return write(path,text.replace("docs/phase6/phase6c2","docs/phase6/phase6d1"),*args,**kw)
            with patch.object(Path,"write_text",destination):
                lab_browser.replay.run("reader")
        return
    write=Path.write_text
    def redirect(path,text,*a,**kw):
        if path.name.endswith("-browser.cjs"):
            text=text.replace("docs/phase6/phase6d","docs/phase6/phase6d1")
            assert "phase6d1" in text
        return write(path,text,*a,**kw)
    lab_browser.OUT=OUT
    with patch.object(Path,"write_text",redirect):
        lab_browser.main(mode)


if __name__=="__main__":
    run(sys.argv[1])

"""Keep checkpoints immutable while exercising their browser and medical cases."""
from pathlib import Path
from unittest.mock import patch
import sys
from tests import reconstruction_replay as previous
from tests.precision_data import OUT

if __name__=="__main__":
    previous.OUT=OUT
    write=Path.write_text
    def redirect(path,text,*args,**kw):
        if path.name.endswith("-browser.cjs"):
            text=text.replace("docs/phase6/phase6d2a","docs/phase6/phase6d2b")
            assert "phase6d2b" in text
        return write(path,text,*args,**kw)
    with patch.object(Path,"write_text",redirect):
        previous.run(sys.argv[1])

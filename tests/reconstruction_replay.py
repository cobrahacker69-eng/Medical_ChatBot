"""Use historical runners, with new evidence paths and explicit review steps."""
import sys
from pathlib import Path
from unittest.mock import patch
from tests import advanced_replay as replay
from tests.reconstruction_data import OUT


def run(mode):
    OUT.joinpath("screens").mkdir(exist_ok=True)
    replay.OUT=OUT
    write=Path.write_text
    def save(path,text,*a,**kw):
        if path.name.endswith("-browser.cjs"):
            text=text.replace("docs/phase6/phase6d1","docs/phase6/phase6d2a")
            assert "phase6d2a" in text
        return write(path,text,*a,**kw)
    if mode=="legacy":
        from tests.test_phase6d import LabAPI
        post=LabAPI.post
        def confirm(t,action,key="",fields=None):
            if action=="confirm" and t.row_for_replay.labs[key].method=="manual":
                assert post(t,"acknowledge",key,dict(page="1",compared=True)).status_code==200
            return post(t,action,key,fields)
        with patch.object(LabAPI,"post",confirm),patch.object(LabAPI,"row_for_replay",property(lambda t:t.vault.records[t.key]),create=True):
            replay.run(mode)
    else:
        with patch.object(Path,"write_text",save):
            replay.run(mode)


if __name__=="__main__":
    run(sys.argv[1])

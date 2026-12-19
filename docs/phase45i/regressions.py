"""Use each frozen runner unchanged, redirecting only the artifact location."""
import runpy
from pathlib import Path

HERE=Path(__file__).resolve().parent
import sys
if len(sys.argv)>1:
    assert sys.argv[1] in ("final","release","checkpoint")
    HERE = HERE/sys.argv[1]
    HERE.mkdir(exist_ok=True)
SOURCE=Path(__file__).resolve().parent.parent

class ReplayPaths:
    def __init__(self,root):
        self.root=root

    def __truediv__(self,name):
        return (self.root if name.endswith((".txt",".tsv")) else HERE)/name

for phase,name,filename in (("phase45b","evaluate","evaluation.json"),
                            ("phase45e","measure","metrics.json"),("phase45f","run","safety.json")):
    root=SOURCE/phase
    runner=runpy.run_path(str(root/"evaluate.py"))[name]
    if phase=="phase45b":
        class Original:
            parent=SOURCE
            def __truediv__(self,name):
                return HERE/name
        runner.__globals__["HERE"]=Original()
        runner()
        continue
    runner.__globals__["HERE"]=ReplayPaths(root)
    if phase=="phase45f":
        # The frozen runner refuses to overwrite a previous result.
        suffix=0
        while (HERE/f"safety{suffix}.json").exists():
            suffix+=1
        runner(f"safety{suffix}")
    else:
        runner()

root = SOURCE/"phase45d"
measure = runpy.run_path(str(root/"evaluate.py"))["measure"]
measure.__globals__["HERE"] = ReplayPaths(root)
for part in ("dev", "holdout"):
    measure("hybrid", part)

for phase, function in [("phase45c","holdout"),("phase45g","measure")]:
    root = SOURCE/phase
    task = runpy.run_path(str(root/"evaluate.py"))[function]
    task.__globals__["HERE"] = ReplayPaths(root)
    task("simulated") if phase=="phase45g" else task()

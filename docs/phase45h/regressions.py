"""Use each frozen runner unchanged, redirecting only the artifact location."""
import runpy
from pathlib import Path

HERE=Path(__file__).resolve().parent

class ReplayPaths:
    def __init__(self,root):
        self.root=root

    def __truediv__(self,name):
        return (self.root if name.endswith(".txt") else HERE)/name

for phase,name,filename in (("phase45b","evaluate","evaluation.json"),
                            ("phase45e","measure","metrics.json"),("phase45f","run","safety.json")):
    root=HERE.parent/phase
    runner=runpy.run_path(str(root/"evaluate.py"))[name]
    if phase=="phase45b":
        runner.__globals__["HERE"]=HERE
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

root = HERE.parent/"phase45d"
measure = runpy.run_path(str(root/"evaluate.py"))["measure"]
measure.__globals__["HERE"] = ReplayPaths(root)
for part in ("dev", "holdout"):
    measure("hybrid", part)

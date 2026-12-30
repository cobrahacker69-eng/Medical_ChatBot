"""Run selected historical cases without modifying their evidence."""
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

out = Path("docs/phase6x/checks").resolve()
out.mkdir(exist_ok=True)
source = Path("docs/phase5x/browser.cjs").read_text(encoding="utf8")
desktop = sys.argv[1:] == ["desktop"]
if desktop:
    source = source.replace("[390,768,1280,1600]", "[1280,1600]")
    source = source.replace("if(width===1280 && !dark)await p.waitForTimeout(61000);", "")
    source = source.replace('output+"/"+mode+".json"', 'output+"/desktop.json"')
source = source[:source.index("const output=")] + 'const output=process.argv[4];\n' + source[source.index("const out="):]
source = source.replace('p.setDefaultTimeout(process.env.MEDINSIGHT_PHASE6C==="1"?30000:12000);',
                        'p.setDefaultTimeout(35000); p.on("response",r=>{if(r.status()>=400)console.log("HTTP",r.status());});')
source = source.replace('for(const n of [1,4]){','for(const n of [1,4]){console.log("prompt",n);')
with TemporaryDirectory(dir=".venv") as tmp:
    runner = Path(tmp)/"browser.cjs"
    runner.write_text(source, encoding="utf8")
    allowed = ("navigation", "digits", "oauth", "focus", "controls", "flows")
    for mode in (["flows"] if desktop else sys.argv[1:] or allowed):
        assert mode in allowed
        if mode == "flows" and not desktop:
            time.sleep(61)  # Respect the live server's rolling POST limit.
        result = subprocess.run(["node", str(runner), "http://127.0.0.1:5000", mode, str(out)], timeout=300)
        print(mode, result.returncode, flush=True)
        result.check_returncode()

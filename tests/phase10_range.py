"""Focused keyboard check for the new range region on a synthetic report."""
import io
from tempfile import TemporaryDirectory
from time import perf_counter
from tests import documents_browser as web
from tests.phase10 import OUT, DEV, page
from medical_reports import extraction

times = []


class MeasuredDirectory(TemporaryDirectory):
    def __exit__(self, *args):
        start = perf_counter()
        result = super().__exit__(*args)
        times.append(round((perf_counter()-start)*1000, 3))
        assert not web.Path(self.name).exists()
        return result


def main():
    reader = web.Path("docs/phase6/phase6c1/reader.cjs").read_text(encoding="utf8")
    prefix = reader.split('  if(mode==="expire-reader"){')[0]
    preview = web.Path("docs/phase6/final/preview.cjs").read_text(encoding="utf8")
    code = prefix.replace("../../../.venv/", "../../.venv/")+preview.split('  if(mode==="reader"){')[0]+"""
  const b=p.getByRole('button',{name:'Inspect range region',exact:true});
  await b.focus();
  await b.press('Enter');
  await p.waitForSelector('#doc-sheet');
  assert((await p.innerText('#doc-image-status')).includes('Native detail'));
  await remove();
  assert.deepEqual(log.errors,[]);
  assert.equal(log.external,0);
  console.log(JSON.stringify({...log,rangeKeyboard:true}));
 } finally {await browser.close();}
})().catch(e=>{console.error(e.name,e.message.slice(0,120));process.exitCode=1});
"""
    buf = io.BytesIO()
    page(DEV, "arial.ttf", 29, "plain").save(buf, format="PNG")
    png = web.base64.b64encode(buf.getvalue()).decode()
    web.logging.getLogger("werkzeug").setLevel(web.logging.ERROR)
    with web.patch("accounts.profile", side_effect=web.fake_profile), web.patch.dict(
            web.app.extensions, auth=web.Accounts(), requests=web.Window(500),
            auth_limit=web.Window(100), ai=None), web.patch.object(
                extraction, "TemporaryDirectory", MeasuredDirectory), TemporaryDirectory(dir="tests") as tmp:
        script = web.Path(tmp)/"range.cjs"
        script.write_text(code, encoding="utf8")
        server = web.make_server("127.0.0.1", 0, web.app, threaded=True)
        thread = web.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            r = web.subprocess.run(["node", str(script), str(server.server_port), "reader"],
                                   input=web.json.dumps(["",png]), text=True, stdout=web.subprocess.PIPE,
                                   check=True, timeout=90)
            data = web.json.loads(r.stdout.strip().splitlines()[-1])
            assert times and not web.app.extensions["documents"].records
            data["scratchCleanupMs"] = times
            print(data)
            (OUT/"range.json").write_text(web.json.dumps(data, indent=2)+"\n")
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == "__main__":
    main()

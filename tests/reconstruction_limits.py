"""Maximum page count, cleanup and preview checks using generated data."""
from tests.reconstruction_data import OUT,json
from tests.ocr_matrix import LabAPI,report,perf_counter


def measure(scanned):
    case=LabAPI()
    case.setUp()
    try:
        body=report(("",)*10,range(1,11)) if scanned else report(("Test|Result|Unit\nFictional|2|mg/L",)*10)
        row=case.add(body)
        start=perf_counter()
        response=case.extract()
        stats=dict(status=response.status_code,ms=round(1000*(perf_counter()-start)),pages=len(row.results))
        assert response.status_code in (200,504,422)
        if response.status_code==200:
            assert len(row.results)==10
            for view in ("source","processed") if scanned else ("source",):
                start=perf_counter()
                page=case.c.get("/api/documents/preview",headers={**case.headers,"X-Page":"10","X-View":view})
                assert page.status_code==200 and page.mimetype=="image/png"
                stats[view]=round(1000*(perf_counter()-start))
        case.remove(case.key)
        assert not row.results and not row.body and not row.job
        return stats
    finally:
        case.doCleanups()


if __name__=="__main__":
    (OUT/"limits.json").write_text(json.dumps(dict(direct=measure(False),scans=measure(True)),indent=2)+"\n")

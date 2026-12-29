"""Worker protocol uses only bounded stdin/stdout. No service configuration."""
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.extend([sys.argv[1], str(Path(__file__).resolve().parents[1])])
    from medical_reports.probe import restrict, local_only
    restrict()
    sys.addaudithook(local_only)
    from medical_reports.config import LIMITS
    from medical_reports.quality import WIRE_BYTES
    from medical_reports.reading import read

    try:
        body = sys.stdin.buffer.read(LIMITS.max_bytes+1)
        if len(body) > LIMITS.max_bytes:
            sys.exit(3)
        kind = sys.argv[2]
        if kind.startswith("preview-"):
            from medical_reports.preview import png
            sys.stdout.buffer.write(png(body,kind,int(sys.argv[3]),WIRE_BYTES))
            sys.exit(0)
        if kind in ("pdf", "png", "jpeg"):
            result = read(body, kind, int(sys.argv[3]))
        elif kind == "preprocess":
            from medical_reports.image_processing import prepare
            with prepare(body, "png") as image:
                result = list(image.size)
        elif kind == "render":
            from medical_reports.rendering import render
            with render(body, 0) as image:
                result = list(image.size)
        elif kind == "startup":
            result = []
        else:
            sys.exit(2)
        output = json.dumps(result, ensure_ascii=False).encode("utf8")
        if len(output) > WIRE_BYTES:
            sys.exit(3)
        sys.stdout.buffer.write(output)
    except MemoryError:
        sys.exit(3)
    except Exception:
        sys.exit(2)

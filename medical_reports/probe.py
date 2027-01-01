"""Standalone isolated validation child. Input on stdin. Only a page count leaves."""
import io
import os
import sys
import warnings


def local_only(event, args):
    if event == "import" and args[0] in {"PIL.ImageMath", "PIL._imagingmath"}:
        raise PermissionError()
    if event == "open" and args[2] & (os.O_CREAT | os.O_TRUNC | os.O_WRONLY | os.O_RDWR | os.O_APPEND):
        raise PermissionError()
    if event.startswith(("socket.", "subprocess.", "os.spawn", "os.system", "os.exec",
                         "os.fork", "os.remove", "os.rename", "os.mkdir", "os.rmdir")):
        raise PermissionError()


def restrict():
    budget = 256 * 1024**2
    if os.name == "nt":
        import ctypes as c
        from ctypes import wintypes as w

        class Basic(c.Structure):
            _fields_ = [("process_time", c.c_int64), ("job_time", c.c_int64),
                        ("flags", w.DWORD), ("min", c.c_size_t), ("max", c.c_size_t),
                        ("processes", w.DWORD), ("affinity", c.c_size_t),
                        ("priority", w.DWORD), ("scheduling", w.DWORD)]

        class Limits(c.Structure):
            _fields_ = [("basic", Basic), ("io", c.c_uint64 * 6),
                        ("memory", c.c_size_t), ("rest", c.c_size_t * 3)]

        kernel = c.WinDLL("kernel32", use_last_error=True)
        kernel.CreateJobObjectW.restype = w.HANDLE
        job = w.HANDLE(kernel.CreateJobObjectW(None, None))
        limits = Limits()
        limits.basic.flags = 0x100 | 0x8 | 0x2  # memory, process count and CPU time
        limits.basic.process_time = 30 * 10_000_000
        limits.basic.processes = 1
        limits.memory = budget
        if not (job and kernel.SetInformationJobObject(job, 9, c.byref(limits), c.sizeof(limits))
                and kernel.AssignProcessToJobObject(job, w.HANDLE(-1))):
            raise RuntimeError()
    else:
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (budget, budget))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
        resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))


def check_pdf(data, limit):
    from pypdf import PdfReader
    from pypdf.generic import IndirectObject
    if not data.startswith(b"%PDF-") or not data.rstrip().endswith(b"%%EOF"):
        return 0
    reader = PdfReader(io.BytesIO(data), strict=True)
    if reader.is_encrypted or reader.xref_objStm or reader.trailer.get("/Prev"):
        return 0
    # Reject interactive and externally linked structures, including escaped names.
    forbidden = {"/A", "/AA", "/OpenAction", "/JS", "/JavaScript", "/Launch", "/URI",
                 "/EmbeddedFiles", "/EmbeddedFile", "/Filespec", "/FileAttachment",
                 "/AcroForm", "/XFA", "/RichMedia", "/SubmitForm", "/GoToR", "/EF",
                 "/F", "/Actions", "/Sound", "/Movie", "/ObjStm", "/Encrypt"}
    def inspect(obj):
        if isinstance(obj, dict):
            for name, value in obj.items():
                if name in forbidden or not inspect(value):
                    return False
        elif isinstance(obj, list):
            return all(inspect(v) for v in obj)
        elif isinstance(obj, str) and obj in forbidden:
            return False
        return True

    if sum(map(len, reader.xref.values())) > 3000:
        return 0
    for generation, entries in reader.xref.items():
        for index, offset in entries.items():
            if index and offset and not inspect(reader.get_object(IndirectObject(index, generation, reader))):
                return 0
    root = reader.trailer["/Root"]
    count = root["/Pages"]["/Count"]
    if not 1 <= count <= limit or len(reader.pages) != count:
        return 0
    for page in reader.pages:
        if page.get("/Type") != "/Page" or min(page.mediabox.width, page.mediabox.height) <= 0:
            return 0
    return int(count)


def check_image(data, kind, side, pixels):
    from PIL import Image
    if kind == "png":
        if not data.startswith(b"\x89PNG\r\n\x1a\n") or not data.endswith(b"\0\0\0\0IEND\xaeB`\x82"):
            return 0
    elif not data.startswith(b"\xff\xd8\xff") or not data.endswith(b"\xff\xd9"):
        return 0
    Image.MAX_IMAGE_PIXELS = pixels
    warnings.simplefilter("error", Image.DecompressionBombWarning)
    with Image.open(io.BytesIO(data), formats=[kind.upper()]) as im:
        if (max(im.size) > side or im.width*im.height > pixels or min(im.size) < 1
                or getattr(im, "n_frames", 1) != 1):
            return 0
        im.verify()
    with Image.open(io.BytesIO(data), formats=[kind.upper()]) as im:
        im.load()
    return 1


if __name__ == "__main__":
    restrict()
    sys.addaudithook(local_only)
    sys.path.append(sys.argv[1])
    kind = sys.argv[2]
    size, pages, side, pixels = map(int, sys.argv[3:])
    data = sys.stdin.buffer.read(size+1)
    try:
        count = check_pdf(data, pages) if kind == "pdf" else check_image(data, kind, side, pixels)
    except (MemoryError, ImportError):
        sys.exit(2)
    except Exception:
        count = 0
    print(count)

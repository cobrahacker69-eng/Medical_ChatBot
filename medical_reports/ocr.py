"""Fixed English Tesseract C API. Accept only raw grayscale pixels inside a child."""
import ctypes as c
import hashlib
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / ".venv" / "Tesseract-OCR"
DLL = ROOT / "libtesseract-5.dll"
MODEL = ROOT / "tessdata" / "eng.traineddata"
MODEL_HASH = "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"


def available():
    return os.name == "nt" and DLL.is_file() and MODEL.is_file()


class English:
    def __init__(self):
        if not available() or MODEL.stat().st_size != 4113088:
            raise OSError()
        with MODEL.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != MODEL_HASH:
                raise OSError()
        with os.add_dll_directory(str(ROOT)):
            self.lib = c.CDLL(str(DLL))
        ptr, n, s = c.c_void_p, c.c_int, c.c_char_p

        def bind(name, result, *args):
            fn = getattr(self.lib, "Tess"+name)
            fn.restype, fn.argtypes = result, list(args)
            return fn

        self.finish = bind("BaseAPIDelete", None, ptr)
        self.clear = bind("BaseAPIClear", None, ptr)
        self.set_image = bind("BaseAPISetImage", None, ptr, s, n, n, n, n)
        self.resolution = bind("BaseAPISetSourceResolution", None, ptr, n)
        self.read = bind("BaseAPIGetUTF8Text", ptr, ptr)
        self.tsv = bind("BaseAPIGetTsvText", ptr, ptr, n)
        self.psm = bind("BaseAPISetPageSegMode", None, ptr, n)
        self.free = bind("DeleteText", None, ptr)
        self.confidence = bind("BaseAPIMeanTextConf", n, ptr)
        init = bind("BaseAPIInit3", n, ptr, s, s)
        self.api = bind("BaseAPICreate", ptr)()
        if not self.api:
            raise MemoryError()
        if init(self.api, os.fsencode(MODEL.parent), b"eng"):
            self.close()
            raise OSError()

    def recognize(self, image, mode=6):
        self.words = []
        self.psm(self.api, mode)
        if image.mode != "L" or image.width*image.height > 6_760_000:
            raise ValueError("invalid_raster")
        pixels = image.tobytes()
        self.set_image(self.api, pixels, image.width, image.height, 1, image.width)
        self.resolution(self.api, 200)
        raw = self.read(self.api)
        try:
            if not raw:
                raise ValueError("recognition_failed")
            text = c.string_at(raw).decode("utf8")
            score = self.confidence(self.api)
            if mode == 6 and text.strip():
                table = self.tsv(self.api, 0)
                try:
                    if table:
                        for row in c.string_at(table).decode("utf8").splitlines():
                            fields = row.split("\t", 11)
                            if len(fields)==12 and fields[0]=="5" and fields[-1]:
                                self.words.append([*map(int,fields[2:10]), float(fields[10]), fields[11][:80]])
                                if len(self.words)==100:
                                    break
                finally:
                    if table:
                        self.free(table)
            return text, score if text.strip() and 0 <= score <= 100 else None
        finally:
            if raw:
                self.free(raw)
            self.clear(self.api)

    def close(self):
        if self.api:
            self.finish(self.api)
            self.api = None

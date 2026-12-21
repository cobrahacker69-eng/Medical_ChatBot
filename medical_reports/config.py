"""Planning ceilings. No environment switch can activate processing."""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Policy:
    processing: bool = False
    permanent_storage: bool = False
    external_processing: bool = False
    max_bytes: int = 5 * 1024 * 1024
    max_pages: int = 10
    max_side: int = 4096
    max_pixels: int = 12_000_000
    timeout_seconds: int = 30
    ttl_seconds: int = 1200
    concurrency: int = 1
    formats: tuple[str, ...] = ("pdf", "png", "jpeg")

    def __post_init__(self):
        for flag in (self.processing, self.permanent_storage, self.external_processing):
            if flag is not False:
                raise ValueError("processing_disabled")
        for name in ("max_bytes", "max_pages", "max_side", "max_pixels",
                     "timeout_seconds", "ttl_seconds", "concurrency"):
            value = getattr(self, name)
            if type(value) is not int or not 1 <= value <= self.__dataclass_fields__[name].default:
                raise ValueError("invalid_limit")
        if (type(self.formats) is not tuple or not self.formats
                or any(type(f) is not str or f not in ("pdf", "png", "jpeg") for f in self.formats)):
            raise ValueError("invalid_format")


LIMITS = Policy()

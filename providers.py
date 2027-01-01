"""External ports. Endpoints are constants, with no redirect or user-supplied host."""
import http.client
import json
import re
import time
from typing import Protocol
from urllib.parse import urlencode, urlsplit


class Unavailable(Exception):
    """No upstream body, credential or user input in exceptions."""


class ProviderFailure(Unavailable):
    """Only application-defined diagnostic codes and numeric HTTP status."""
    def __init__(self, code, status=None):
        from operations import record
        record("provider_timeout" if code == "timeout" else "provider_failure")
        self.code = code
        self.status = status
        super().__init__(code)


class Generator(Protocol):
    def generate(self, context: dict, passages: list, questions: list) -> dict: ...


class References(Protocol):
    def search(self, topic: str) -> list: ...


class CareFinder(Protocol):
    def find(self, location: dict, kind: str) -> list: ...


MEDLINE = "https://wsearch.nlm.nih.gov/ws/query"
GROQ = "https://api.groq.com/openai/v1/chat/completions"
RX = "https://rxnav.nlm.nih.gov/REST/rxcui.json"
FDA = "https://api.fda.gov/drug/label.json"
SPL = "https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/"
UUID = r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}"


class Quota(Unavailable):
    pass


RESPONSES = "https://api.openai.com/v1/responses"
NEARBY = "https://places.googleapis.com/v1/places:searchNearby"
TEXT_SEARCH = "https://places.googleapis.com/v1/places:searchText"


def fetch(endpoint, *, params=None, body=None, headers=None, timeout=5, limit=65536):
    if (endpoint not in (MEDLINE, RESPONSES, NEARBY, TEXT_SEARCH, GROQ, RX, FDA)
            and not re.fullmatch(re.escape(SPL) + UUID + r"\.xml", endpoint)):
        raise Unavailable()
    url = urlsplit(endpoint)
    path = url.path + ("?" + urlencode(params) if params else "")
    deadline = time.monotonic() + timeout
    for attempt in range(2 if endpoint == MEDLINE else 1):
        conn = http.client.HTTPSConnection(url.hostname, timeout=timeout)
        try:
            conn.request("POST" if body else "GET", path, body=body, headers=headers or {})
            response = conn.getresponse()
            if response.status == 429:
                raise Quota()
            if response.status in (502, 503, 504) and not attempt and endpoint == MEDLINE:
                continue
            if response.status != 200:
                code = "invalid_credentials" if response.status == 401 else "http_failure"
                if response.status == 403:
                    code = "access_denied"
                if response.status in (408, 504):
                    code = "timeout"
                raise ProviderFailure(code, response.status)
            if response.getheader("Content-Encoding", "identity") != "identity":
                raise ProviderFailure("unexpected_encoding")
            data = bytearray()
            while len(data) <= limit:
                if time.monotonic() >= deadline:
                    raise ProviderFailure("timeout")
                chunk = response.read1(min(8192, limit + 1 - len(data)))
                if not chunk:
                    return bytes(data)
                data.extend(chunk)
        except TimeoutError:
            raise ProviderFailure("timeout") from None
        except (OSError, http.client.HTTPException, ValueError):
            raise ProviderFailure("http_failure") from None
        finally:
            conn.close()
        break
    raise ProviderFailure("response_too_large")


def post_json(endpoint, data, headers, timeout=5):
    try:
        result = json.loads(fetch(endpoint, body=json.dumps(data).encode(),
                                  headers={"Content-Type": "application/json", "Accept": "application/json",
                                           "User-Agent": "MedInsight-Local/2.1", **headers},
                                  timeout=timeout))
        if isinstance(result, dict):
            return result
    except (ValueError, RecursionError):
        raise ProviderFailure("invalid_http_json") from None
    raise ProviderFailure("invalid_envelope")

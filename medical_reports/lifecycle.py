"""Pure state rules, independent of authorization and physical cleanup."""
from enum import Enum


class State(Enum):
    RECEIVED = "received"
    VALIDATING = "validating"
    VALIDATED = "validated"
    EXTRACTING = "extracting"
    REVIEW = "review_required"
    READY = "ready"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    DELETED = "deleted"


class Failure(Enum):
    FORMAT = "unsupported_format"
    LIMIT = "limit_exceeded"
    CORRUPT = "invalid_document"
    EXTRACTION = "extraction_failed"
    TIMEOUT = "timeout"
    UNAVAILABLE = "unavailable"


def error_response(code: Failure) -> dict[str, str]:
    return {"error": code.value if type(code) is Failure else Failure.UNAVAILABLE.value}


_NEXT = {
    State.RECEIVED: State.VALIDATING,
    State.VALIDATING: State.VALIDATED,
    State.VALIDATED: State.EXTRACTING,
    State.EXTRACTING: State.REVIEW,
    State.REVIEW: State.READY,
}


def validate_transition(current: State, target: State, *, approved: bool = False,
                        failure: Failure | None = None) -> None:
    if type(current) is not State or type(target) is not State:
        raise ValueError("invalid_state")
    if approved is not (target is State.READY):
        raise ValueError("invalid_review")
    if target is State.FAILED:
        if type(failure) is not Failure:
            raise ValueError("invalid_failure")
    elif failure is not None:
        raise ValueError("invalid_failure")
    if target is State.DELETED and current is not State.DELETED:
        return
    if target is State.EXPIRED and current in (*_NEXT, State.READY):
        return
    if current in _NEXT and target in (_NEXT[current], State.CANCELLED, State.FAILED):
        return
    raise ValueError("invalid_transition")

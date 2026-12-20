"""Stateless Supabase Auth REST transport. Never log payloads or provider errors."""
import base64
import json
import re
import time
import socket
import ssl
from http.client import HTTPSConnection
from uuid import UUID
from local_demo import signup_trace


SAFE_CODES = {
    "invalid_credentials", "email_not_confirmed", "user_banned", "email_provider_disabled",
    "provider_disabled", "over_request_rate_limit", "captcha_failed", "validation_failed",
    "unexpected_failure", "request_timeout", "bad_jwt", "session_not_found", "session_expired",
    "user_not_found", "anonymous_provider_disabled", "email_address_invalid",
}


class AuthError(Exception):
    def __init__(self, status=503, *, duplicate=False, reason="unclassified", http=None):
        self.reason = reason
        self.http = http
        self.status = status
        self.duplicate = duplicate


class Supabase:
    def __init__(self, url, key):
        if not re.fullmatch(r"https://[a-z0-9]+\.supabase\.co", url) or not key.startswith("sb_publishable_"):
            raise AuthError()
        self.host = url[8:]
        self.key = key

    def call(self, path, body=None, token=None, method="POST"):
        operation = {"signup":"registration", "recover":"recovery-request", "resend":"signup-resend",
                     "token?grant_type=pkce":"google", "token?grant_type=password":"login",
                     "token?grant_type=refresh_token":"refresh"}.get(path, "provider")
        if path == "verify":
            operation = "recovery-verify" if body.get("type") == "recovery" else "signup-verify"
        elif path == "user":
            operation = "password-update" if method == "PUT" else "identity"
        elif path.startswith("logout"):
            operation = "logout"
        signup_trace(operation + " started")
        sending = path in ("signup", "recover", "resend")
        conn = HTTPSConnection(self.host, timeout=15 if sending else 6)
        headers = {"apikey": self.key, "Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        try:
            conn.request(method, "/auth/v1/" + path, json.dumps(body) if body else None, headers)
            signup_trace(operation + " request sent")
            response = conn.getresponse()
            signup_trace(f"Supabase HTTP {response.status}")
            raw = response.read(65537)
            if response.status >= 300:
                # Map known setup failures instead of treating every failed signup as a duplicate.
                if path in ("token?grant_type=password", "user") and method != "PUT":
                    try:
                        payload = json.loads(raw)
                    except (ValueError, UnicodeError):
                        payload = {}
                    code = payload.get("error_code") or payload.get("code") if isinstance(payload, dict) else None
                    reason = code if isinstance(code, str) and code in SAFE_CODES else "provider_rejected"
                    status = response.status
                    mapped = 429 if status == 429 else 400 if status in (400,401,403,422) else 503
                    if (reason in ("email_provider_disabled", "provider_disabled", "unexpected_failure")
                            or (status in (401,403) and not token and not code)):
                        mapped = 503
                    raise AuthError(mapped, reason=reason, http=status)
                payload = json.loads(raw or b"{}")
                error = payload.get("error_code") if isinstance(payload, dict) else None
                if sending:
                    known = {"email_address_not_authorized", "over_email_send_rate_limit",
                             "over_request_rate_limit", "email_address_invalid", "weak_password",
                             "signup_disabled", "email_provider_disabled", "unexpected_failure",
                             "validation_failed", "provider_disabled", "email_exists",
                             "user_already_exists", "user_not_found", "email_address_not_confirmed"}
                    reason = error if isinstance(error, str) and error in known else "provider_rejected"
                    signup_trace(reason)
                    if reason in ("over_email_send_rate_limit", "over_request_rate_limit") or response.status == 429:
                        raise AuthError(429, reason=reason, http=response.status)
                    if reason in ("email_address_not_authorized", "unexpected_failure", "email_provider_disabled"):
                        raise AuthError(502, reason=reason, http=response.status)
                    if path == "signup" and reason in ("email_exists", "user_already_exists"):
                        signup_trace("privacy-preserving response")
                        raise AuthError(400, duplicate=True, reason=reason, http=response.status)
                    if reason == "user_not_found" and path in ("recover", "resend"):
                        # Keep account existence private. This is not a delivery receipt.
                        return {}
                if error in ("weak_password", "same_password"):
                    raise AuthError(422)
                if (error in ("signup_disabled", "email_provider_disabled", "provider_disabled",
                              "email_address_not_authorized", "unexpected_failure")
                        or (response.status in (401,403) and not token and not error)):
                    raise AuthError()
                raise AuthError(429 if response.status == 429 else 400 if response.status in (400,401,403,422) else 503)
            data = json.loads(raw or b"{}")
            if isinstance(data, dict) and len(raw) <= 65536:
                if path == "signup":
                    if not data.get("id") and not data.get("access_token"):
                        signup_trace("unexpected signup response")
                        raise AuthError()
                    signup_trace("confirmation timestamp present" if data.get("confirmation_sent_at")
                                 else "no confirmation timestamp; delivery unknown")
                elif sending:
                    signup_trace("request accepted; delivery unknown")
                return data
        except AuthError:
            raise
        except TimeoutError:
            signup_trace("timeout; outcome unknown")
            raise AuthError(504, reason="timeout") from None
        except socket.gaierror:
            raise AuthError(reason="dns_failure") from None
        except ssl.SSLError:
            raise AuthError(reason="tls_failure") from None
        except OSError:
            raise AuthError(reason="connection_failure") from None
        except ValueError:
            raise AuthError(reason="invalid_response") from None
        except Exception:
            signup_trace("connection or response parsing failed")
        finally:
            conn.close()
        raise AuthError()

    def verified(self, tokens):
        try:
            access = tokens["access_token"]
            # Supabase validates this exact bearer remotely before we consume its claims.
            user = self.call("user", token=access, method="GET")
            header, payload, sig = access.split(".")
            claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
            uid = UUID(user["id"])
            UUID(claims["session_id"])
            if (not sig or not tokens["refresh_token"] or claims["sub"] != str(uid)
                    or claims["iss"] != f"https://{self.host}/auth/v1"
                    or claims["role"] != "authenticated" or claims["aud"] != "authenticated"
                    or claims["exp"] <= time.time() or not user.get("email_confirmed_at")
                    or user.get("is_anonymous") or not user["email"]):
                raise AuthError(400, reason="identity_checks_failed")
            return dict(uid=uid, email=user["email"], exp=claims["exp"], access_token=access,
                        refresh_token=tokens["refresh_token"], metadata=user.get("user_metadata") or {})
        except AuthError:
            raise
        except Exception:
            raise AuthError(400, reason="invalid_session_response") from None

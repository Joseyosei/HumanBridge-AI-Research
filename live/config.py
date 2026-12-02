"""Validation shared by the live API and private agent worker."""
from collections.abc import Mapping
import os
from urllib.parse import urlsplit


def _environment(env: Mapping[str, str] | None) -> Mapping[str, str]:
    return os.environ if env is None else env


def personaplex_url_is_valid(env: Mapping[str, str] | None = None) -> bool:
    value = _environment(env).get("PERSONAPLEX_URL", "").strip()
    try:
        parsed = urlsplit(value)
        return (
            parsed.scheme in {"ws", "wss"}
            and bool(parsed.hostname)
            and not parsed.path
            and not parsed.query
            and not parsed.fragment
        )
    except ValueError:
        return False


def proxy_auth_is_configured(env: Mapping[str, str] | None = None) -> bool:
    values = _environment(env)
    key = values.get("MODAL_PROXY_KEY", "").strip()
    secret = values.get("MODAL_PROXY_SECRET", "").strip()
    if bool(key) != bool(secret):
        return False

    try:
        host = (urlsplit(values.get("PERSONAPLEX_URL", "")).hostname or "").lower()
    except ValueError:
        return False
    return not host.endswith(".modal.run") or bool(key and secret)


def personaplex_proxy_headers(env: Mapping[str, str] | None = None) -> dict[str, str]:
    values = _environment(env)
    if not proxy_auth_is_configured(values):
        raise RuntimeError(
            "Provide both Modal proxy credentials for a .modal.run endpoint; "
            "leave both empty for a private direct endpoint."
        )

    try:
        host = (urlsplit(values.get("PERSONAPLEX_URL", "")).hostname or "").lower()
    except ValueError:
        return {}
    if not host.endswith(".modal.run"):
        return {}
    key = values.get("MODAL_PROXY_KEY", "").strip()
    secret = values.get("MODAL_PROXY_SECRET", "").strip()
    return {"Modal-Key": key, "Modal-Secret": secret}

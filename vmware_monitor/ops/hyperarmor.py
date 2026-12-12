"""Fixed read-only HyperArmor deployment summary transport."""

from __future__ import annotations

import contextvars
import functools
import inspect
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import yaml

from vmware_monitor.config import resolve_config_path
from vmware_monitor.ops.hyperarmor_projection import project

_ROUTE = "/api/v1/deployment/summary"
_MAX_BYTES = 1024 * 1024


class SummaryError(ValueError):
    """Fixed, non-sensitive error classification."""

    def __init__(self, code):
        self.code = code
        super().__init__(code)


_ALIAS = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}\Z")
_BOUND = contextvars.ContextVar("hyperarmor_bound", default=None)
_ENV = re.compile(r"[A-Z][A-Z0-9_]{0,127}\Z")


class _UniqueLoader(yaml.SafeLoader):
    pass


def _unique_mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in result:
            raise ValueError("Duplicate configuration key")
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


_UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _unique_mapping)


def resolve_console(target: str, config_path: Path | None = None) -> dict:
    """Resolve an explicit alias, rejecting collisions with vSphere targets."""
    if not isinstance(target, str) or not _ALIAS.fullmatch(target):
        raise ValueError("Invalid HyperArmor console alias")
    try:
        raw = (
            yaml.load(  # nosec B506 - _UniqueLoader subclasses yaml.SafeLoader
                resolve_config_path(config_path).read_text(encoding="utf-8"),
                Loader=_UniqueLoader,
            )
            or {}
        )
    except (yaml.YAMLError, OSError, TypeError):
        raise ValueError("Invalid HyperArmor console configuration") from None
    if not isinstance(raw, dict) or not isinstance(raw.get("hyperarmor_consoles"), dict):
        raise ValueError("HyperArmor console configuration unavailable")
    targets = raw.get("targets", [])
    if not isinstance(targets, list) or any(
        isinstance(x, dict) and str(x.get("name", "")).casefold() == target.casefold()
        for x in targets
    ):
        raise ValueError("HyperArmor console alias conflicts with a vSphere target")
    consoles = raw["hyperarmor_consoles"]
    if (
        sum(isinstance(k, str) and k.casefold() == target.casefold() for k in consoles) != 1
        or target not in consoles
    ):
        raise ValueError("HyperArmor console alias not configured")
    item = consoles[target]
    if not isinstance(item, dict):
        raise ValueError("Invalid HyperArmor console configuration")
    url, ca, token_env, environment = (
        item.get("url"),
        item.get("ca_file"),
        item.get("token_env"),
        item.get("environment"),
    )
    if not all(
        isinstance(x, str) and x for x in (url, ca, token_env, environment)
    ) or not _ENV.fullmatch(token_env):
        raise ValueError("Invalid HyperArmor console configuration")
    try:
        parsed = urlsplit(url)
        hostname = parsed.hostname
        parsed.port
    except ValueError:
        raise ValueError("Invalid HyperArmor console configuration") from None
    if (
        parsed.scheme != "https"
        or not hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.path not in ("", "/")
    ):
        raise ValueError("Invalid HyperArmor console configuration")
    if not Path(ca).is_file():
        raise ValueError("HyperArmor CA file unavailable")
    return {
        "url": url.rstrip("/"),
        "ca": ca,
        "token_env": token_env,
        "environment": environment.strip(),
        "target": target,
    }


def bound_console():
    return _BOUND.get()


def bind_console(func):
    signature = inspect.signature(func)

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        values = signature.bind(*args, **kwargs).arguments
        try:
            snapshot = resolve_console(values.get("target"), values.get("config"))
        except ValueError:
            raise SummaryError("INVALID_CONFIGURATION") from None
        if not snapshot["environment"]:
            raise SummaryError("INVALID_CONFIGURATION")
        mark = _BOUND.set(snapshot)
        try:
            return func(*args, **kwargs)
        finally:
            _BOUND.reset(mark)

    return wrapper


def fetch_summary(target: str, config_path: Path | None = None, *, transport=None) -> dict:
    config = _BOUND.get() or resolve_console(target, config_path)
    if config["target"] != target:
        raise ValueError("Invalid HyperArmor console alias")
    token = os.environ.get(config["token_env"], "")
    if not token or "\r" in token or "\n" in token:
        raise ValueError("HyperArmor bearer credential unavailable")
    try:
        with httpx.Client(
            verify=config["ca"],
            trust_env=False,
            follow_redirects=False,
            timeout=15,
            transport=transport,
        ) as client:
            with client.stream(
                "GET",
                config["url"] + _ROUTE,
                headers={"Authorization": "Bearer " + token, "Accept": "application/json"},
            ) as response:
                if response.status_code in (401, 403):
                    raise SummaryError("AUTHORIZATION_DENIED")
                if response.status_code != 200:
                    raise SummaryError("SERVICE_ERROR")
                if (
                    response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
                    != "application/json"
                ):
                    raise SummaryError("INVALID_RESPONSE")
                body = bytearray()
                for chunk in response.iter_bytes():
                    body.extend(chunk)
                    if len(body) > _MAX_BYTES:
                        raise SummaryError("RESPONSE_TOO_LARGE")
        payload = json.loads(body)
        try:
            result = project(payload)
        except (ValueError, TypeError, KeyError):
            raise SummaryError("INVALID_RESPONSE") from None
    except httpx.TimeoutException:
        raise SummaryError("TIMEOUT") from None
    except httpx.HTTPError:
        raise SummaryError("SERVICE_ERROR") from None
    except (json.JSONDecodeError, UnicodeError):
        raise SummaryError("INVALID_RESPONSE") from None
    observed = datetime.now(timezone.utc)
    # Inventory freshness is a per-host threshold, not a summary freshness SLA.
    as_of = datetime.fromisoformat(result["asOf"].replace("Z", "+00:00"))
    elapsed = (observed - as_of).total_seconds()
    age_seconds = int(elapsed) if elapsed >= 0 else None
    return {
        "source": {"kind": "hyperarmor_deployment_summary", "target": target},
        "observedAt": observed.isoformat(),
        "summaryAgeSeconds": age_seconds,
        "summaryFreshness": "unknown",
        "summary": result,
    }

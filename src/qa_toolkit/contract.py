"""Check that real responses follow the OpenAPI document that clients rely on."""

import re
from collections.abc import Mapping
from typing import Any, Protocol

from jsonschema import Draft202012Validator


class Response(Protocol):
    """The part of an httpx, httpx2 or Starlette TestClient response that is used."""

    @property
    def request(self) -> Any: ...
    @property
    def status_code(self) -> int: ...
    @property
    def headers(self) -> Mapping[str, str]: ...
    @property
    def content(self) -> bytes: ...
    def read(self) -> bytes: ...
    def json(self) -> Any: ...


class ContractError(AssertionError):
    """The API did something that its OpenAPI document does not say."""


class Contract:
    """An OpenAPI 3.1 document, such as `app.openapi()` in FastAPI."""

    def __init__(self, document: Mapping[str, Any]) -> None:
        if not str(document.get("openapi", "")).startswith("3.1"):
            raise ValueError("Only OpenAPI 3.1 documents are supported")
        self._document = document
        # Fixed paths first: /users/me must not match /users/{id}.
        paths = sorted(document.get("paths", {}), key=lambda path: (path.count("{"), path))
        self._paths = [(_path_pattern(path), path) for path in paths]

    def watch(self, client: Any) -> None:
        """Check every response that this client receives from now on."""
        client.event_hooks["response"].append(self._read_and_check)

    def check(self, response: Response) -> None:
        """Raise ContractError when the status or the JSON body is not documented."""
        method = response.request.method.lower()
        path = response.request.url.path
        where = f"{method.upper()} {path} -> {response.status_code}"
        operation = self._operation(method, path, where)
        documented = operation.get("responses", {})
        status = str(response.status_code)
        for key in (status, f"{status[0]}XX", "default"):
            if key in documented:
                break
        else:
            raise ContractError(f"{where}: status not documented, only {sorted(documented)}")
        content = self._resolve(documented[key]).get("content", {})
        if not content:
            return
        media_type = response.headers.get("content-type", "").split(";")[0].strip().lower()
        if media_type not in content:
            raise ContractError(
                f"{where}: content type {media_type!r} not documented, only {sorted(content)}"
            )
        schema = content[media_type].get("schema")
        if schema is None or not media_type.endswith("json"):
            return
        # The components go along, so that "#/components/..." references resolve.
        validator = Draft202012Validator(
            {"allOf": [schema], "components": self._document.get("components", {})}
        )
        errors = sorted(validator.iter_errors(response.json()), key=lambda error: error.json_path)
        if errors:
            details = "; ".join(f"{error.json_path}: {error.validator}" for error in errors)
            raise ContractError(f"{where}: body does not match the schema ({details})")

    def _read_and_check(self, response: Response) -> None:
        response.read()
        self.check(response)

    def _operation(self, method: str, path: str, where: str) -> Mapping[str, Any]:
        for pattern, name in self._paths:
            if pattern.fullmatch(path) and method in self._document["paths"][name]:
                operation: Mapping[str, Any] = self._document["paths"][name][method]
                return operation
        raise ContractError(f"{where}: operation not documented")

    def _resolve(self, item: Mapping[str, Any]) -> Mapping[str, Any]:
        reference = item.get("$ref")
        if reference is None:
            return item
        target: Any = self._document
        for part in reference.removeprefix("#/").split("/"):
            target = target[part]
        return self._resolve(target)


def _path_pattern(path: str) -> re.Pattern[str]:
    parts = re.split(r"(\{[^}]+\})", path)
    return re.compile("".join("[^/]+" if p.startswith("{") else re.escape(p) for p in parts))

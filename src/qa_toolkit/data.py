"""Valid test data, where each test names only what it changes."""

import copy
from collections.abc import Mapping
from itertools import count
from typing import Any


class Template:
    """Build a new valid payload on each call.

    >>> user = Template({"name": "Ana", "address": {"city": "Luanda"}})
    >>> user(address__city="Huambo")
    {'name': 'Ana', 'address': {'city': 'Huambo'}}

    `unique` lists text fields that get a different ending each time, such as an email or a slug.
    """

    def __init__(self, base: Mapping[str, Any], *, unique: Mapping[str, str] | None = None) -> None:
        self._base = copy.deepcopy(dict(base))
        self._unique = dict(unique or {})
        self._numbers = count(1)
        for path in self._unique:
            self._parent(self._base, path)

    def __call__(self, **changes: Any) -> dict[str, Any]:
        data = copy.deepcopy(self._base)
        number = next(self._numbers)
        generated = {path: text.format(n=number) for path, text in self._unique.items()}
        for path, value in (generated | changes).items():
            parent, key = self._parent(data, path)
            parent[key] = copy.deepcopy(value)
        return data

    def without(self, path: str) -> dict[str, Any]:
        """The same payload with one field missing."""
        data = self()
        parent, key = self._parent(data, path)
        if key not in parent:
            raise KeyError(f"{path!r} is not in the template")
        del parent[key]
        return data

    @staticmethod
    def _parent(data: dict[str, Any], path: str) -> tuple[dict[str, Any], str]:
        *parents, key = path.split("__")
        target: Any = data
        for part in parents:
            # A typing mistake must fail here, not create a field the API ignores.
            if not isinstance(target, dict) or part not in target:
                raise KeyError(f"{path!r} is not in the template")
            target = target[part]
        if not isinstance(target, dict):
            raise KeyError(f"{path!r} is not in the template")
        return target, key

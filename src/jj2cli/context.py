"""Building the template context from the parsed data sources."""

import functools
import logging
from collections.abc import Mapping


def dict_squash(base: Mapping, update: Mapping, *, _path: tuple = ()) -> dict:
    """Merge `update` into a copy of `base`, and return the copy.

    Later values win, and dicts are merged recursively. A `None` value removes
    the key, so that templates see it as undefined. When a dict and a non-dict
    meet under the same key, the later one wins, with a warning that names the
    key path. Neither argument is changed: dicts from `update` are copied,
    lists and scalars are not. `_path` is only for the recursion.
    """
    merged = dict(base)
    for key, value in update.items():
        path = (*_path, str(key))
        old = merged.get(key)
        if (
            key in merged
            and value is not None
            and isinstance(old, Mapping) != isinstance(value, Mapping)
        ):
            logging.warning(
                '%s: a %s replaces a %s',
                '.'.join(path),
                type(value).__name__,
                type(old).__name__,
            )
        if isinstance(value, Mapping):
            merged[key] = dict_squash(old if isinstance(old, Mapping) else {}, value, _path=path)
        elif value is None:
            merged.pop(key, None)
        else:
            merged[key] = value
    return merged


def nest(dest: str, value):
    """Put `value` at the dotted key path `dest`: nest('a.b', 1) gives {'a': {'b': 1}}."""
    return functools.reduce(lambda inner, key: {key: inner}, reversed(dest.split('.')), value)

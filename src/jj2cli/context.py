"""Building the template context from the parsed data sources."""

from collections.abc import Mapping


def dict_squash(base: Mapping, update: Mapping) -> dict:
    """Merge `update` into a copy of `base`, and return the copy.

    Later values win, and dicts are merged recursively. A `None` value removes
    the key, so that templates see it as undefined. Neither argument is
    changed: dicts from `update` are copied, lists and scalars are not.
    """
    merged = dict(base)
    for key, value in update.items():
        if isinstance(value, Mapping):
            old = merged.get(key)
            merged[key] = dict_squash(old if isinstance(old, Mapping) else {}, value)
        elif value is None:
            merged.pop(key, None)
        else:
            merged[key] = value
    return merged

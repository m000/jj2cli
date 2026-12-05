"""Building the template context from the parsed data sources."""
from typing import Mapping


def dict_squash(d, u):
    """ Squashes contents of u on d.
    :param d: Dictionary to be updated.
    :type dict: dict
    :param u: Dictionary with updates to be applied.
    :type dict: dict
    :return: Updated version of d.
    :rtype: dict
    """
    for k, v in u.items():
        dv = d.get(k, {})
        if not isinstance(dv, Mapping):
            d[k] = v
        elif isinstance(v, Mapping):
            d[k] = dict_squash(dv, v)
        else:
            d[k] = v
    return d

import argparse
import configparser
import json
import logging
import os
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from .context import nest
from .defaults import CONTEXT_FORMATS, CONTEXT_FORMATS_ALIASES, yaml_load

# A context destination: Python-style names, separated by dots (app.host).
DEST_PATTERN = re.compile(r'[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*')


@dataclass(frozen=True)
class DataSpec:
    """The parts of a data spec, `[dest=]path[:format]`."""

    path: Path | None  # None for stdin, and for the ENV format.
    fmt: str | None  # None when neither the spec nor the extension gives a format.
    dest: str | None  # None for the top level of the context.


def parse_dataspec(spec: str) -> DataSpec:
    """Split a data spec of the form `[dest=]path[:format]` into its parts.

    The part before the first `=` is a destination only when it is a dotted
    name, so `./a=b.json` is a path. An empty path or `-` is stdin. A leading
    `~` in the path is expanded, because shells do not always expand it after
    `dest=`. Without a format, the format comes from the file extension.
    """
    dest, sep, rest = spec.partition('=')
    if not (sep and DEST_PATTERN.fullmatch(dest)):
        dest, rest = None, spec
    # NB: Split at the last `:` only when the part after it cannot belong to a
    #   path. This keeps Windows drive letters in the path: C:\data.json.
    path, sep, fmt = rest.rpartition(':')
    if not sep or '/' in fmt or '\\' in fmt:
        path, fmt = rest, ''
    path = Path(path).expanduser() if path not in ('', '-') else None
    match fmt:
        case '' | '?':
            fmt = CONTEXT_FORMATS_ALIASES.get(path.suffix[1:].lower()) if path else None
        case known if known in CONTEXT_FORMATS_ALIASES:
            fmt = CONTEXT_FORMATS_ALIASES[known]
        case _:
            raise ValueError(f'unknown format {fmt!r} in data spec {spec!r}')
    return DataSpec(path, fmt, dest)


class InputDataType:
    """Factory for creating jj2cli input data types.

    Instances of InputDataType are typically passed as type= arguments to the
    ArgumentParser add_argument() method.

    Keyword Arguments:
        - mode -- A string indicating how the file is to be opened. Accepts the
            same values as the builtin open() function.
        - bufsize -- The file's desired buffer size. Accepts the same values as
            the builtin open() function.
        - encoding -- The file's encoding. Accepts the same values as the
            builtin open() function.
        - errors -- A string indicating how encoding and decoding errors are to
            be handled. Accepts the same value as the builtin open() function.
    """
    def __init__(self, mode='r', bufsize=-1, encoding=None, errors=None):
        self._mode = mode
        self._bufsize = bufsize
        self._encoding = encoding
        self._errors = errors

    def __call__(self, dspec):
        try:
            spec = parse_dataspec(dspec)
        except ValueError as e:
            raise argparse.ArgumentTypeError(str(e)) from e
        path, fmt = spec.path, spec.fmt

        # check for formats that don't use file input
        if fmt == 'ENV' and path is not None:
            logging.warning("Ignoring source for %s format: %s", fmt, path)
            path = None

        # open stream and return InputData object
        if path is None:
            if fmt == 'ENV':
                iostr = None
            elif 'r' in self._mode:
                iostr = sys.stdin
            elif 'w' in self._mode:
                # XXX: Is there a use-case we could use this?
                iostr = sys.stdout
            else:
                raise ValueError("Invalid mode %r for std streams." % self._mode)
        else:
            try:
                iostr = path.open(self._mode, self._bufsize, self._encoding, self._errors)
            except FileNotFoundError as e:
                # FileNotFoundError will be reraised later by InputData.parse(),
                # depending on # whether the -I flag has been specified.
                iostr = e

        return InputData(iostr, fmt, spec.dest, source=str(path) if path else '-')


class InputData:
    def __init__(self, iostr, fmt=None, ctx_dst=None, source='-'):
        self._iostr = iostr
        self._fmt = fmt
        self._ctx_dst = ctx_dst
        self.source = source  # The path, or - for stdin, for messages.

    def __repr__(self):
        ioinfo = (self._iostr
                if self._iostr is None or isinstance(self._iostr, FileNotFoundError)
                else '%s:%s:%s' % (self._iostr.name, self._iostr.mode, self._iostr.encoding))
        return '%s(%s, %s, %s)' % (type(self).__name__, ioinfo, self.fmt, self._ctx_dst)

    @property
    def fmt(self):
        return self._fmt

    @fmt.setter
    def set_fmt(self, v):
        if v in CONTEXT_FORMATS:
            self._fmt = v
        else:
            raise ValueError("Invalid format %s." % v)

    def parse(self, ignore_missing=False, fallback_format='ini'):
        """Parses the data from the data stream of the object.
        If ignore_missing is set, missing files will produce and empty dict.
        If no format is set for the object, fallback_format is used.
        With a context destination, the data is put under that key path.
        Without one, the data must be a mapping. An empty YAML file gives {}.
        """
        fmt = self._fmt if self._fmt is not None else fallback_format
        if isinstance(self._iostr, FileNotFoundError):
            if ignore_missing is True:
                return {}
            raise self._iostr
        data = getattr(self, '_parse_%s' % fmt)()
        if data is None:  # An empty YAML file.
            data = {}
        if self._ctx_dst:
            return nest(self._ctx_dst, data)
        match data:
            case Mapping():
                return data
            case _:
                raise ValueError(
                    f'{self.source}: the top level is a {type(data).__name__}, not a mapping. '
                    f'Give it a key with a context destination: name={self.source}'
                )

    def _parse_ENV(self):
        """Loads data from shell environment.
        """
        return os.environ.copy()

    def _parse_env(self):
        """Parses a .env file with python-dotenv: quotes, export, comments.
        Variables in values (${VAR}) are not expanded.
        """
        # NB: Imported here, so that only runs that read env data pay for the
        #   import (about 30 ms).
        from dotenv import dotenv_values  # noqa: PLC0415

        return dotenv_values(stream=self._iostr, interpolate=False)

    def _parse_ini(self):
        """Parses windows-style ini files.
        """
        class MyConfigParser(configparser.ConfigParser):
            def as_dict(self):
                """ Export as dict
                :rtype: dict
                """
                d = dict(self._sections)
                for k in d:
                    d[k] = dict(self._defaults, **d[k])
                    d[k].pop('__name__', None)
                return d
        ini = MyConfigParser()
        ini.read_file(self._iostr)
        return ini.as_dict()

    def _parse_json(self):
        return json.load(self._iostr)

    def _parse_yaml(self):
        if yaml_load is None:
            raise RuntimeError("YAML data parser invoked, but no YAML support is present.")
        return yaml_load(self._iostr)

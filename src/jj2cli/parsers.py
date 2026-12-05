import argparse
import configparser
import io
import json
import logging
import os
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import yaml

from .context import nest
from .errors import JJ2Error
from .defaults import CONTEXT_FORMATS_ALIASES, yaml_load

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
    """Argparse type for data specs: turns a spec into an InputData.

    Pass an instance as type= to ArgumentParser.add_argument(). It parses the
    spec, but does not open the file: InputData.parse() does that.
    """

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

        # NB: The file is not opened here. argparse calls this while it parses the
        #   command line, and nothing would close the file. InputData.parse() reads
        #   it with Path.read_text(), which closes it.
        match fmt, path:
            case 'ENV', _:
                iostr = None
            case _, None:
                iostr = sys.stdin
            case _, _:
                iostr = path
        return InputData(iostr, fmt, spec.dest, source=str(path) if path else '-')


class InputData:
    def __init__(self, iostr, fmt=None, ctx_dst=None, source='-'):
        # iostr: a Path that parse() reads, an open stream (stdin), or None
        # for the ENV format.
        self._iostr = iostr
        self._fmt = fmt
        self._ctx_dst = ctx_dst
        self.source = source  # The path, or - for stdin, for messages.

    def __repr__(self):
        return f'{type(self).__name__}({self.source}, {self._fmt}, {self._ctx_dst})'

    def parse(self, ignore_missing=False, fallback_format='ini'):
        """Reads and parses the data of the object.
        If ignore_missing is set, missing files will produce and empty dict.
        If no format is set for the object, fallback_format is used.
        With a context destination, the data is put under that key path.
        Without one, the data must be a mapping. An empty YAML file gives {}.
        """
        fmt = self._fmt if self._fmt is not None else fallback_format
        try:
            text = self._read()
        except FileNotFoundError:
            if ignore_missing:
                return {}
            raise
        data = self._load(fmt, text)
        if data is None:  # An empty YAML file.
            data = {}
        if self._ctx_dst:
            return nest(self._ctx_dst, data)
        match data:
            case Mapping():
                return data
            case _:
                raise JJ2Error(
                    f'{self.source}: the top level is a {type(data).__name__}, not a mapping. '
                    f'Give it a key with a context destination: name={self.source}'
                )

    def _read(self):
        """The text of the data: from the file, from stdin, or none for ENV."""
        match self._iostr:
            case Path() as path:
                try:
                    return path.read_text()
                except UnicodeDecodeError as e:
                    message = f'{self.source}: not valid {e.encoding} text ({e.reason})'
                    raise JJ2Error(message) from e
            case None:  # The ENV format reads no input.
                return ''
            case stream:
                return stream.read()

    def _load(self, fmt, text):
        """Parses the text in the given format. Errors name the source."""
        try:
            return getattr(self, f'_parse_{fmt}')(text)
        except yaml.MarkedYAMLError as e:
            # NB: PyYAML's message spans several lines, with the faulty line and a
            #   ^ under the error. Its fields give the same in one line.
            where = self.source
            if (mark := e.problem_mark) is not None:
                where += f':{mark.line + 1}:{mark.column + 1}'
            raise JJ2Error(f'{where}: {e.problem}') from e
        except (ValueError, configparser.Error, yaml.YAMLError) as e:
            raise JJ2Error(f"{self.source}: {' '.join(str(e).split())}") from e

    def _parse_ENV(self, _text):
        """Loads data from shell environment.
        """
        return os.environ.copy()

    def _parse_env(self, text):
        """Parses a .env file with python-dotenv: quotes, export, comments.
        Variables in values (${VAR}) are not expanded.
        """
        # NB: Imported here, so that only runs that read env data pay for the
        #   import (about 30 ms).
        from dotenv import dotenv_values  # noqa: PLC0415

        return dotenv_values(stream=io.StringIO(text), interpolate=False)

    def _parse_ini(self, text):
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
        ini.read_string(text, source=self.source)
        return ini.as_dict()

    def _parse_json(self, text):
        return json.loads(text)

    def _parse_yaml(self, text):
        if yaml_load is None:
            raise RuntimeError("YAML data parser invoked, but no YAML support is present.")
        return yaml_load(text)

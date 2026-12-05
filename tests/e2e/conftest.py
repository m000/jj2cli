"""Fixtures for end-to-end tests."""

import io
import sys
from dataclasses import dataclass

import pytest

from jj2 import render


@dataclass
class Result:
    """Outcome of one jj2 run."""

    exit_code: int
    stdout: str
    stderr: str


@pytest.fixture
def jj2(monkeypatch, capsys, tmp_path):
    """Run jj2 in this process, the way the console script runs it.

    Arguments are converted to strings, so paths can be passed as they are.
    `stdin` is the text that jj2 reads from standard input. `env` sets extra
    environment variables. The current directory is `tmp_path`.

    The exit code is what the console script would exit with, also when
    argparse exits. Exceptions that jj2 does not handle are raised to the test.
    """
    monkeypatch.chdir(tmp_path)

    def run(*args, stdin='', env=None):
        monkeypatch.setattr(sys, 'argv', ['jj2', *map(str, args)])
        monkeypatch.setattr(sys, 'stdin', io.StringIO(stdin))
        for name, value in (env or {}).items():
            monkeypatch.setenv(name, value)
        try:
            exit_code = render()
        except SystemExit as e:  # argparse: -h, --version, usage errors.
            exit_code = e.code
        out, err = capsys.readouterr()
        return Result(exit_code, out, err)

    return run

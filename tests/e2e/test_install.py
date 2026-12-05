"""How jj2 is installed and started."""

import importlib.metadata
import subprocess
import sys

from helpers import EXIT_OK


def test_console_scripts():
    """The package installs one command, jj2."""
    scripts = importlib.metadata.distribution('jj2cli').entry_points.select(group='console_scripts')
    assert {script.name: script.value for script in scripts} == {'jj2': 'jj2cli:render'}


def test_python_m():
    """python -m jj2cli runs jj2, and its help names the command jj2."""
    result = subprocess.run(
        [sys.executable, '-m', 'jj2cli', '--help'], capture_output=True, text=True, check=False
    )
    assert result.returncode == EXIT_OK
    assert result.stdout.startswith('usage: jj2 ')

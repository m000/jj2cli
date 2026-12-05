"""How jj2 is installed and started."""

import importlib.metadata


def test_console_scripts():
    """The package installs one command, jj2."""
    scripts = importlib.metadata.distribution('jj2cli').entry_points.select(group='console_scripts')
    assert {script.name: script.value for script in scripts} == {'jj2': 'jj2cli:render'}

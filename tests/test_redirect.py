"""jj2cli only installs jj2 and its jj2 command."""

import importlib.metadata


def test_depends_on_jj2():
    assert importlib.metadata.requires('jj2cli') == ['jj2>=0.7.0b1']


def test_jj2_command():
    scripts = importlib.metadata.distribution('jj2cli').entry_points.select(group='console_scripts')
    assert {script.name: script.value for script in scripts} == {'jj2': 'jj2:render'}

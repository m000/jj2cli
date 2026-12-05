"""Merging several data sources into one context."""

import pytest

from helpers import EXIT_ERROR


@pytest.fixture
def sources(tmp_path):
    """A base and an override file, where the override has an empty `port:`."""
    (tmp_path / 'base.yaml').write_text('port: 80\nhost: example.org\n')
    (tmp_path / 'override.yaml').write_text('port:\n')
    return 'base.yaml', 'override.yaml'


def test_null_removes_key(jj2, tmp_path, sources):
    (tmp_path / 'template.j2').write_text('{{ port | default(8080) }} {{ host }}')
    assert jj2('template.j2', *sources).stdout == '8080 example.org'


def test_null_key_is_undefined(jj2, tmp_path, sources):
    (tmp_path / 'template.j2').write_text('{{ port }}')
    result = jj2('template.j2', *sources)
    assert result.exit_code == EXIT_ERROR
    assert "'port' is undefined" in result.stderr

"""Command-line options."""

import jinja2
import pytest

from helpers import cases


@pytest.fixture
def nginx(resources):
    """Template, data and expected output of the nginx example."""
    return (
        resources / 'tpl' / 'nginx.conf.j2',
        resources / 'data' / 'nginx_data.json',
        (resources / 'out' / 'nginx.conf').read_text(),
    )


def test_missing_data_file_is_an_error(jj2, nginx):
    template, data, _ = nginx
    with pytest.raises(FileNotFoundError, match='missing.json'):
        jj2(template, data, 'missing.json')


@pytest.mark.parametrize('option', ['-I', '--ignore-missing'])
def test_ignore_missing(jj2, nginx, option):
    template, data, expected = nginx
    assert jj2(option, template, data, 'missing.json').stdout == expected


@pytest.mark.parametrize('options', cases(default=[], strict=['--undefined', 'strict']))
def test_undefined_strict(jj2, tmp_path, options):
    (tmp_path / 'template.j2').write_text('XXX{{ undefined_var }}XXX')
    (tmp_path / 'data.json').write_text('{}')
    with pytest.raises(jinja2.UndefinedError, match='undefined_var'):
        jj2(*options, 'template.j2', 'data.json')


@pytest.mark.parametrize(
    ('mode', 'expected'),
    cases(
        normal=('normal', 'XXXXXX'),
        debug=('debug', 'XXX{{ undefined_var }}XXX'),
    ),
)
def test_undefined(jj2, tmp_path, mode, expected):
    (tmp_path / 'template.j2').write_text('XXX{{ undefined_var }}XXX')
    (tmp_path / 'data.json').write_text('{}')
    assert jj2('--undefined', mode, 'template.j2', 'data.json').stdout == expected

"""Command-line options."""

import pytest

from helpers import EXIT_ERROR, EXIT_OK, EXIT_USAGE, cases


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
    result = jj2(template, data, 'missing.json')
    assert result.exit_code == EXIT_ERROR
    assert 'missing.json: No such file or directory' in result.stderr


@pytest.mark.parametrize('option', ['-I', '--ignore-missing'])
def test_ignore_missing(jj2, nginx, option):
    template, data, expected = nginx
    assert jj2(option, template, data, 'missing.json').stdout == expected


@pytest.mark.parametrize('options', cases(default=[], strict=['--undefined', 'strict']))
def test_undefined_strict(jj2, tmp_path, options):
    (tmp_path / 'template.j2').write_text('XXX{{ undefined_var }}XXX')
    (tmp_path / 'data.json').write_text('{}')
    result = jj2(*options, 'template.j2', 'data.json')
    assert result.exit_code == EXIT_ERROR
    assert "template.j2:1: 'undefined_var' is undefined" in result.stderr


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


@pytest.mark.parametrize(
    ('args', 'exit_code', 'stream', 'text'),
    cases(
        help=(['-h'], EXIT_OK, 'stdout', 'usage: jj2'),
        version=(['--version'], EXIT_OK, 'stdout', 'jj2cli '),
        missing_argument=(
            ['template.j2'],
            EXIT_USAGE,
            'stderr',
            'the following arguments are required',
        ),
        unknown_option=(
            ['--no-such-option', 't.j2', 'd.json'],
            EXIT_USAGE,
            'stderr',
            'unrecognized arguments',
        ),
    ),
)
def test_exit_codes(jj2, args, exit_code, stream, text):
    result = jj2(*args)
    assert result.exit_code == exit_code
    assert text in getattr(result, stream)

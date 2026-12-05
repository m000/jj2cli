"""Errors in the input: one line on stderr, exit code 1, no traceback."""

import logging

import pytest

from helpers import EXIT_ERROR, cases


@pytest.fixture
def files(tmp_path):
    """Templates and data files, good and bad."""
    (tmp_path / 'ok.j2').write_text('{{ name }}')
    (tmp_path / 'bad.j2').write_text('{{ name }\n')
    (tmp_path / 'undef.j2').write_text('line1\n{{ missing }}\n')
    (tmp_path / 'div.j2').write_text('{{ 1 / 0 }}')
    (tmp_path / 'sub').mkdir()
    (tmp_path / 'sub' / 'inc.j2').write_text('x\n{% include "sub/part.j2" %}\n')
    (tmp_path / 'sub' / 'part.j2').write_text('a\nb\n{{ missing }}\n')
    (tmp_path / 'ok.json').write_text('{"name": "x"}')
    (tmp_path / 'bad.json').write_text('{"name": "x",}')
    (tmp_path / 'bad.yaml').write_text('name: [x\n')
    (tmp_path / 'bad.ini').write_text('[server\nport = 1\n')
    (tmp_path / 'list.json').write_text('[1, 2]')
    (tmp_path / 'binary.json').write_bytes(b'\xff\xfe')
    return tmp_path


@pytest.mark.parametrize(
    ('args', 'message'),
    cases(
        missing_data_file=(['ok.j2', 'missing.json'], 'missing.json: No such file or directory'),
        missing_template=(['missing.j2', 'ok.json'], 'missing.j2: template not found'),
        template_syntax=(['bad.j2', 'ok.json'], "bad.j2:1: unexpected '}'"),
        undefined=(['undef.j2', 'ok.json'], "undef.j2:2: 'missing' is undefined"),
        undefined_in_include=(['sub/inc.j2', 'ok.json'], "sub/part.j2:3: 'missing' is undefined"),
        python_error=(['div.j2', 'ok.json'], 'div.j2:1: ZeroDivisionError: division by zero'),
        # NB: The wording of JSON errors differs between Python versions.
        bad_json=(['ok.j2', 'bad.json'], 'bad.json: '),
        bad_yaml=(
            ['ok.j2', 'bad.yaml'],
            "bad.yaml:2:1: expected ',' or ']', but got '<stream end>'",
        ),
        bad_ini=(
            ['ok.j2', 'bad.ini:ini'],
            "bad.ini: File contains no section headers. file: 'bad.ini'",
        ),
        not_utf8=(['ok.j2', 'binary.json'], 'binary.json: not valid utf-8 text'),
        not_a_mapping=(['ok.j2', 'list.json'], 'list.json: the top level is a list, not a mapping'),
        output_dir_missing=(
            ['ok.j2', 'ok.json', '-o', 'no-such-dir/out'],
            'no-such-dir/out: No such file or directory',
        ),
    ),
)
def test_error_message(jj2, files, args, message):
    result = jj2(*args)
    assert result.exit_code == EXIT_ERROR
    assert result.stderr.startswith(f'jj2: error: {message}')
    assert len(result.stderr.splitlines()) == 1
    assert 'Traceback' not in result.stderr


def test_traceback_logged_for_debug(jj2, files, caplog):
    """With -vvv, the traceback of an input error is logged."""
    caplog.set_level(logging.DEBUG)
    jj2('-vvv', 'ok.j2', 'missing.json')
    assert 'Traceback' in caplog.text


def test_unexpected_error(jj2, files):
    """An exception jj2 does not know is reported with its traceback."""
    (files / 'broken.py').write_text('def alter_context(context):\n    raise KeyError("x")\n')
    result = jj2('ok.j2', 'ok.json', '--customize=broken.py')
    assert result.exit_code == EXIT_ERROR
    assert 'Traceback' in result.stderr
    assert "KeyError: 'x'" in result.stderr
    assert 'jj2: unexpected error' in result.stderr


def test_error_message_json_position(jj2, files):
    """The JSON message, whatever its wording, gives the line and column."""
    assert ': line 1 column 1' in jj2('ok.j2', 'bad.json').stderr

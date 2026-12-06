"""Unit tests for jj2.parsers."""

import gc
import io
import warnings
from pathlib import Path

import pytest

from helpers import cases
from jj2.errors import JJ2Error
from jj2.parsers import DataSpec, InputData, InputDataType, parse_dataspec


@pytest.mark.parametrize(
    ('spec', 'expected'),
    cases(
        plain=('data.json', DataSpec(Path('data.json'), 'json', None)),
        dest=('web=data.json', DataSpec(Path('data.json'), 'json', 'web')),
        dotted_dest=('app.host=data.yaml', DataSpec(Path('data.yaml'), 'yaml', 'app.host')),
        format=('data.cfg:ini', DataSpec(Path('data.cfg'), 'ini', None)),
        dest_and_format=('web=data.cfg:ini', DataSpec(Path('data.cfg'), 'ini', 'web')),
        format_alias=('data.cfg:yml', DataSpec(Path('data.cfg'), 'yaml', None)),
        extension_alias=('data.yml', DataSpec(Path('data.yml'), 'yaml', None)),
        extension_upper_case=('DATA.JSON', DataSpec(Path('DATA.JSON'), 'json', None)),
        unknown_extension=('data.txt', DataSpec(Path('data.txt'), None, None)),
        stdin=('-', DataSpec(None, None, None)),
        stdin_format=('-:json', DataSpec(None, 'json', None)),
        stdin_empty_path=(':json', DataSpec(None, 'json', None)),
        stdin_dest=('web=-:json', DataSpec(None, 'json', 'web')),
        environment=(':ENV', DataSpec(None, 'ENV', None)),
        environment_dest=('env=:ENV', DataSpec(None, 'ENV', 'env')),
        equals_in_path=('./a=b.json', DataSpec(Path('./a=b.json'), 'json', None)),
        dest_not_a_name=('my-app=data.json', DataSpec(Path('my-app=data.json'), 'json', None)),
        windows_drive=('C:\\data.json', DataSpec(Path('C:\\data.json'), 'json', None)),
        windows_drive_format=('C:\\data.cfg:ini', DataSpec(Path('C:\\data.cfg'), 'ini', None)),
    ),
)
def test_parse_dataspec(spec, expected):
    assert parse_dataspec(spec) == expected


def test_parse_dataspec_unknown_format():
    with pytest.raises(ValueError, match="unknown format 'jsn'"):
        parse_dataspec('data.json:jsn')


@pytest.mark.parametrize(
    ('spec', 'expected'),
    cases(
        path=('~/data.json', DataSpec(Path('/home/test/data.json'), 'json', None)),
        dest=('web=~/data.json', DataSpec(Path('/home/test/data.json'), 'json', 'web')),
        dotted_dest=(
            'app.host=~/data.yaml',
            DataSpec(Path('/home/test/data.yaml'), 'yaml', 'app.host'),
        ),
    ),
)
def test_parse_dataspec_expands_tilde(monkeypatch, spec, expected):
    """jj2 expands ~ itself, since shells do not expand it after dest=."""
    monkeypatch.setenv('HOME', '/home/test')
    assert parse_dataspec(spec) == expected


@pytest.mark.parametrize(
    ('text', 'fmt', 'dest', 'expected'),
    cases(
        empty_yaml=('', 'yaml', None, {}),
        empty_yaml_dest=('', 'yaml', 'web', {'web': {}}),
        list_dest=('[1, 2]', 'json', 'items', {'items': [1, 2]}),
        scalar_dest=('42', 'json', 'answer', {'answer': 42}),
    ),
)
def test_input_data_parse(text, fmt, dest, expected):
    assert InputData(io.StringIO(text), fmt, dest, source='data').parse() == expected


@pytest.mark.parametrize(
    ('text', 'fmt', 'kind'),
    cases(
        list_json=('[1, 2]', 'json', 'list'),
        scalar_json=('42', 'json', 'int'),
        list_yaml=('- a\n- b\n', 'yaml', 'list'),
    ),
)
def test_input_data_parse_not_a_mapping(text, fmt, kind):
    data = InputData(io.StringIO(text), fmt, source='list.json')
    message = f'list.json: the top level is a {kind}, not a mapping'
    with pytest.raises(JJ2Error, match=message) as excinfo:
        data.parse()
    assert 'name=list.json' in str(excinfo.value)


@pytest.mark.parametrize(
    ('text', 'expected'),
    cases(
        plain=('A=plain', {'A': 'plain'}),
        double_quotes=('B="double quoted"', {'B': 'double quoted'}),
        single_quotes=("C='single quoted'", {'C': 'single quoted'}),
        export=('export D=exported', {'D': 'exported'}),
        comment_line=('# E=commented out\nA=1', {'A': '1'}),
        equals_in_value=('F=has=equals', {'F': 'has=equals'}),
        spaces_around=('G = spaced', {'G': 'spaced'}),
        inline_comment=('H=value # inline comment', {'H': 'value'}),
        escaped_quotes=('I="say \\"hi\\""', {'I': 'say "hi"'}),
        empty_value=('J=', {'J': ''}),
        multi_line=('K="line1\nline2"', {'K': 'line1\nline2'}),
        no_interpolation=('A=1\nL=${A}-x', {'A': '1', 'L': '${A}-x'}),
    ),
)
def test_parse_env(text, expected):
    assert InputData(io.StringIO(text), 'env').parse() == expected


def test_input_data_closes_file(tmp_path):
    """The file of a data spec is closed after reading: no ResourceWarning."""
    (tmp_path / 'data.json').write_text('{"a": 1}')
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always', ResourceWarning)
        data = InputDataType()(str(tmp_path / 'data.json'))
        assert data.parse() == {'a': 1}
        del data
        gc.collect()
    assert [w for w in caught if issubclass(w.category, ResourceWarning)] == []


@pytest.mark.parametrize(
    'text',
    cases(
        python_name='cmd: !!python/name:os.system',
        python_tuple='point: !!python/tuple [1, 2]',
    ),
)
def test_parse_yaml_rejects_python_tags(text):
    """YAML data gives plain data only: no Python objects, and no callables.
    PyYAML's FullLoader, which jj2 used before SafeLoader, accepts these tags.
    """
    data = InputData(io.StringIO(text), 'yaml', source='data.yaml')
    with pytest.raises(JJ2Error, match='data.yaml:1:.*could not determine a constructor'):
        data.parse()

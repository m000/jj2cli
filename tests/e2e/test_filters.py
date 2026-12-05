"""Built-in filters."""

import json

import pytest

from helpers import cases


@pytest.fixture
def render(jj2, tmp_path):
    """Render a template string with data from a dict."""

    def run(template, data=None, env=None):
        (tmp_path / 'template.j2').write_text(template)
        (tmp_path / 'data.json').write_text(json.dumps(data or {}))
        return jj2('template.j2', 'data.json', env=env).stdout

    return run


@pytest.mark.parametrize(
    ('value', 'expected'),
    cases(
        plain=('word', 'word'),
        space=('two words', "'two words'"),
        quote=("it's", """'it'"'"'s'"""),
    ),
)
def test_sh_quote(render, value, expected):
    assert render('{{ value|sh_quote }}', {'value': value}) == expected


def test_sh_which(render, tmp_path):
    bin_dir = tmp_path / 'bin'
    bin_dir.mkdir()
    tool = bin_dir / 'mytool'
    tool.write_text('#!/bin/sh\n')
    tool.chmod(0o755)
    template = '{{ "mytool"|sh_which }}|{{ "missing"|sh_which }}'
    assert render(template, env={'PATH': str(bin_dir)}) == f'{tool}|None'

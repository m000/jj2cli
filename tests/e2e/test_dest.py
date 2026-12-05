"""Context destinations: dest=path[:format] puts a source under a key."""

import pytest

from helpers import EXIT_ERROR, EXIT_USAGE, cases


@pytest.fixture
def files(tmp_path):
    """Data files for the destination tests."""
    (tmp_path / 'data.json').write_text('{"name": "web1"}')
    (tmp_path / 'base.yaml').write_text('app:\n  name: shop\n')
    (tmp_path / 'host.yaml').write_text('name: host1\n')
    (tmp_path / 'data.cfg').write_text('[server]\nport = 80\n')
    return tmp_path


@pytest.mark.parametrize(
    ('template', 'sources', 'expected'),
    cases(
        dest=('{{ web.name }}', ['web=data.json'], 'web1'),
        dotted_dest=(
            '{{ app.name }} {{ app.host.name }}',
            ['base.yaml', 'app.host=host.yaml'],
            'shop host1',
        ),
        dest_and_format=('{{ web.server.port }}', ['web=data.cfg:ini'], '80'),
        same_key_twice=(
            '{{ a.name }} {{ b.name }}',
            ['a=data.json', 'b=host.yaml'],
            'web1 host1',
        ),
    ),
)
def test_dest(jj2, files, template, sources, expected):
    (files / 'template.j2').write_text(template)
    assert jj2('template.j2', *sources).stdout == expected


def test_dest_stdin(jj2, files):
    (files / 'template.j2').write_text('{{ web.name }}')
    assert jj2('template.j2', 'web=-:json', stdin='{"name": "piped"}').stdout == 'piped'


def test_dest_environment(jj2, files):
    (files / 'template.j2').write_text('{{ env.MYVAR }}')
    assert jj2('template.j2', 'env=:ENV', env={'MYVAR': 'test'}).stdout == 'test'


def test_unknown_format_is_an_error(jj2, files):
    (files / 'template.j2').write_text('{{ name }}')
    result = jj2('template.j2', 'data.json:jsn')
    assert result.exit_code == EXIT_USAGE
    assert "unknown format 'jsn'" in result.stderr


def test_dest_tilde(jj2, files):
    """A ~ that the shell left alone, as zsh does after dest=, is expanded by jj2."""
    (files / 'template.j2').write_text('{{ web.name }}')
    assert jj2('template.j2', 'web=~/data.json', env={'HOME': str(files)}).stdout == 'web1'


def test_empty_yaml_file(jj2, files):
    (files / 'empty.yaml').write_text('')
    (files / 'template.j2').write_text('{{ name }}')
    assert jj2('template.j2', 'data.json', 'empty.yaml').stdout == 'web1'


def test_list_needs_dest(jj2, files):
    (files / 'list.json').write_text('[1, 2]')
    (files / 'template.j2').write_text("{{ items | join(',') }}")
    result = jj2('template.j2', 'list.json')
    assert result.exit_code == EXIT_ERROR
    assert 'list.json: the top level is a list' in result.stderr
    assert jj2('template.j2', 'items=list.json').stdout == '1,2'

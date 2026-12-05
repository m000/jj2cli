"""Customization from Python files: --filters, --tests, --customize."""

import pytest

from helpers import cases


@pytest.fixture
def render(jj2, resources, tmp_path):
    """Render a template string with one option that loads a Python file."""
    (tmp_path / 'data.json').write_text('{"a": "1"}')

    def run(option, resource, template):
        (tmp_path / 'template.j2').write_text(template)
        # With `=`, the option takes one file and leaves the positionals alone.
        return jj2('template.j2', 'data.json', f'{option}={resources / resource}').stdout

    return run


def test_filters(render):
    assert render('--filters', 'custom_filters.py', '{{ a|parentheses }}') == '(1)'


def test_tests(render):
    template = '{% if a|int is custom_odd %}odd{% endif %}'
    assert render('--tests', 'custom_tests.py', template) == 'odd'


@pytest.mark.parametrize(
    ('template', 'expected'),
    # The ids are hook names, so they keep their `_`.
    cases(
        {
            'j2_environment_params': ('<% if 1 %>1<% else %>2<% endif %>', '1'),
            'j2_environment': ('<< my_function("hey") >>', 'my function says "hey"'),
            'alter_context': ('<< ADD >>', '127'),
            'extra_filters': ('<< ADD|parentheses >>', '(127)'),
            'extra_tests': ('<% if ADD|int is custom_odd %>odd<% endif %>', 'odd'),
        }
    ),
)
def test_customize(render, template, expected):
    assert render('--customize', 'customize.py', template) == expected


def test_customize_without_hooks(render):
    """A file without hooks keeps the default behaviour."""
    assert render('--customize', 'custom_filters.py', '{% if 1 %}{{ a }}{% endif %}') == '1'

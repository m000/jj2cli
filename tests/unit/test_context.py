"""Unit tests for jj2cli.context."""

import functools
import logging

import pytest

from helpers import cases
from jj2cli.context import dict_squash, nest


@pytest.mark.parametrize(
    ('base', 'update', 'expected'),
    cases(
        disjoint_keys=({'a': 1}, {'b': 2}, {'a': 1, 'b': 2}),
        empty_update=({'a': 1}, {}, {'a': 1}),
        empty_base=({}, {'a': {'x': 1}}, {'a': {'x': 1}}),
        later_scalar_wins=({'a': 1}, {'a': 2}, {'a': 2}),
        nested_dicts_merge=({'a': {'x': 1}}, {'a': {'y': 2}}, {'a': {'x': 1, 'y': 2}}),
        deep_dicts_merge=(
            {'a': {'b': {'x': 1, 'y': 1}}},
            {'a': {'b': {'y': 2}}},
            {'a': {'b': {'x': 1, 'y': 2}}},
        ),
        dict_replaces_scalar=({'a': 1}, {'a': {'x': 1}}, {'a': {'x': 1}}),
        scalar_replaces_dict=({'a': {'x': 1}}, {'a': 1}, {'a': 1}),
        list_replaces_list=({'a': [1, 2]}, {'a': [3]}, {'a': [3]}),
        none_removes_key=({'a': 1, 'b': 1}, {'a': None}, {'b': 1}),
        nested_none_removes_key=({'a': {'x': 1, 'y': 1}}, {'a': {'x': None}}, {'a': {'y': 1}}),
    ),
)
def test_dict_squash(base, update, expected):
    assert dict_squash(base, update) == expected


def test_dict_squash_sources_in_order():
    """Merging several sources the way the CLI does: the last source wins."""
    sources = [{'a': 1, 'b': 1, 'c': 1}, {'b': 2, 'c': 2}, {'c': 3}]
    assert functools.reduce(dict_squash, sources, {}) == {'a': 1, 'b': 2, 'c': 3}


def test_dict_squash_sources_unchanged():
    """Merging into a new dict, as the CLI does, leaves the sources unchanged."""
    first = {'a': {'x': 1}}
    second = {'a': {'y': 2}}
    functools.reduce(dict_squash, [first, second], {})
    assert first == {'a': {'x': 1}}
    assert second == {'a': {'y': 2}}


def test_dict_squash_arguments_unchanged():
    """A direct call returns a new dict and changes neither argument."""
    base = {'a': {'x': 1}, 'b': 1}
    update = {'a': {'y': 2}, 'b': 2, 'c': {'z': 3}}
    result = dict_squash(base, update)
    assert base == {'a': {'x': 1}, 'b': 1}
    assert update == {'a': {'y': 2}, 'b': 2, 'c': {'z': 3}}
    # New dicts, not the ones from the arguments.
    assert result is not base
    assert result['a'] is not base['a']
    assert result['a'] is not update['a']
    assert result['c'] is not update['c']


@pytest.mark.parametrize(
    ('base', 'update', 'message'),
    cases(
        dict_over_scalar=({'a': {'b': 1}}, {'a': {'b': {'x': 1}}}, 'a.b: a dict replaces a int'),
        scalar_over_dict=({'a': {'x': 1}}, {'a': 'off'}, 'a: a str replaces a dict'),
        list_over_dict=({'a': {'x': 1}}, {'a': [1]}, 'a: a list replaces a dict'),
    ),
)
def test_dict_squash_type_conflict_warns(caplog, base, update, message):
    caplog.set_level(logging.WARNING)
    dict_squash(base, update)
    assert [(r.levelname, r.getMessage()) for r in caplog.records] == [('WARNING', message)]


@pytest.mark.parametrize(
    ('base', 'update'),
    cases(
        same_types=({'a': {'x': 1}, 'b': 1}, {'a': {'x': 2}, 'b': 'two'}),
        new_key=({'a': 1}, {'b': {'x': 1}}),
        none_removes=({'a': {'x': 1}}, {'a': None}),
    ),
)
def test_dict_squash_no_warning(caplog, base, update):
    caplog.set_level(logging.WARNING)
    dict_squash(base, update)
    assert caplog.records == []


@pytest.mark.parametrize(
    ('dest', 'value', 'expected'),
    cases(
        one_key=('a', 1, {'a': 1}),
        dotted=('a.b.c', 1, {'a': {'b': {'c': 1}}}),
        dict_value=('a.b', {'x': 1}, {'a': {'b': {'x': 1}}}),
        list_value=('items', [1, 2], {'items': [1, 2]}),
    ),
)
def test_nest(dest, value, expected):
    assert nest(dest, value) == expected

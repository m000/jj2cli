"""Helpers for test files. pytest puts tests/ on sys.path (`pythonpath`)."""

import itertools

import pytest

# Exit codes of jj2.
EXIT_OK = 0
EXIT_ERROR = 1  # The run failed: data, template or output.
EXIT_USAGE = 2  # Wrong usage: argparse errors.


def cases(dict_cases=None, /, **named_cases):
    """Specify pytest parametrization values and ids together.

    Returns the argvalues for @pytest.mark.parametrize, with an id on each case:

        @pytest.mark.parametrize(
            ('param1', 'param2'),
            cases(
                plain=('word', 'word'),
                with_space=('two words', "'two words'"),  # id: with-space
                pair=((1, 2), '1 2'),  # param1=(1, 2)
            ),
        )

        @pytest.mark.parametrize(
            'param1',
            cases({
                'keep_underscore': 'word',  # id: keep_underscore
                '**not a name**': 'word',  # id: **not a name**
            }),
        )

        @pytest.mark.parametrize(
            'param1',
            cases(
                plain='word',
                pair=((1, 2),),  # param1=(1, 2)
            ),
        )

    Helper quirks:

    - When using `named_cases`, any `_` in the keyword becomes `-` in the
      id. E.g. `with_space` gives `with-space`. Using `dict_cases` (second
      example) allows ids that keep their `_` or are not valid Python names.
    - Each case is a tuple with one value per parameter. With a single
      parameter (third example), a bare value also works (`plain`), but a
      tuple value must be wrapped in its own tuple (`pair`), or it is read
      as two values.
    """
    # NB: pytest.param() bundles the values of one case with its id. Each item in
    #   the argvalues list of parametrize can be a pytest.param() instead of a
    #   plain tuple of values, so no separate ids= list is needed. It can also
    #   carry marks for one case (marks=pytest.mark.xfail).
    #   See: https://docs.pytest.org/en/stable/example/parametrize.html#set-marks-or-test-id-for-individual-parametrized-test
    #
    # NB: pytest.param() takes one positional argument per test parameter: the
    #   lambda spreads a tuple into them, and passes any other value as the only
    #   one. This is the reason for the tuple quirk in the docstring.
    param = lambda case_id, values: pytest.param(
        *(values if isinstance(values, tuple) else (values,)), id=case_id
    )
    named_pairs = ((name.replace('_', '-'), values) for name, values in named_cases.items())
    return list(itertools.starmap(param, itertools.chain((dict_cases or {}).items(), named_pairs)))

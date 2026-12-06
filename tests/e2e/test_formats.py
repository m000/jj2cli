"""Data formats: detection by extension, fallback, override, stdin."""

import shutil
from dataclasses import dataclass
from pathlib import Path

import pytest

from helpers import EXIT_ERROR, cases

# The env format has no sections, so it has its own template.
TEMPLATES = {
    'env': 'nginx-env.conf.j2',
    'ini': 'nginx.conf.j2',
    'json': 'nginx.conf.j2',
    'yaml': 'nginx.conf.j2',
}

# A known extension of another format, to show that an explicit format wins.
WRONG_EXTENSIONS = {
    'env': 'json',
    'ini': 'json',
    'json': 'ini',
    'yaml': 'json',
}


@dataclass
class Case:
    """The nginx example in one data format."""

    fmt: str
    template: Path
    data: Path
    expected: str


def make_case(resources, fmt):
    template = resources / 'tpl' / TEMPLATES[fmt]
    return Case(
        fmt=fmt,
        template=template,
        data=resources / 'data' / f'nginx_data.{fmt}',
        expected=(resources / 'out' / template.stem).read_text(),
    )


@pytest.fixture(params=sorted(TEMPLATES))
def case(request, resources):
    return make_case(resources, request.param)


def copy_as(src, dst):
    shutil.copyfile(src, dst)
    return dst


def test_extension(jj2, case):
    assert jj2(case.template, case.data).stdout == case.expected


def test_extension_yml(jj2, resources, tmp_path):
    case = make_case(resources, 'yaml')
    data = copy_as(case.data, tmp_path / 'data.yml')
    assert jj2(case.template, data).stdout == case.expected


def test_fallback_format(jj2, tmp_path, case):
    data = copy_as(case.data, tmp_path / 'data')
    assert jj2(f'--fallback-format={case.fmt}', case.template, data).stdout == case.expected


def test_fallback_format_yml(jj2, resources, tmp_path):
    case = make_case(resources, 'yaml')
    data = copy_as(case.data, tmp_path / 'data')
    assert jj2('--fallback-format=yml', case.template, data).stdout == case.expected


def test_format_overrides_extension(jj2, tmp_path, case):
    data = copy_as(case.data, tmp_path / f'data.{WRONG_EXTENSIONS[case.fmt]}')
    assert jj2(case.template, f'{data}:{case.fmt}').stdout == case.expected


@pytest.mark.parametrize(
    ('options', 'spec'),
    cases(
        dash_fallback=(['--fallback-format={fmt}'], '-'),
        empty_path_format=([], ':{fmt}'),
        dash_format=(['--'], '-:{fmt}'),
    ),
)
def test_stdin(jj2, case, options, spec):
    options = [option.format(fmt=case.fmt) for option in options]
    spec = spec.format(fmt=case.fmt)
    result = jj2(*options, case.template, spec, stdin=case.data.read_text())
    assert result.stdout == case.expected


def test_default_fallback_is_ini(jj2, resources, tmp_path):
    case = make_case(resources, 'ini')
    data = copy_as(case.data, tmp_path / 'data')
    assert jj2(case.template, data).stdout == case.expected


@pytest.mark.parametrize('fmt', ['env', 'json', 'yaml'])
def test_default_fallback_rejects_other_formats(jj2, resources, tmp_path, fmt):
    data = copy_as(make_case(resources, fmt).data, tmp_path / 'data')
    result = jj2(resources / 'tpl' / 'nginx.conf.j2', data)
    assert result.exit_code == EXIT_ERROR
    assert 'no section headers' in result.stderr


@pytest.mark.parametrize(
    ('options', 'spec'),
    cases(
        empty_path=([], ':ENV'),
        dash=(['--'], '-:ENV'),
        file_ignored=([], 'ignored.env:ENV'),
    ),
)
def test_ENV(jj2, tmp_path, options, spec):
    (tmp_path / 'template.j2').write_text('XXX{{ MYVAR }}XXX')
    (tmp_path / 'ignored.env').write_text('MYVAR=bad')
    result = jj2(*options, 'template.j2', spec, env={'MYVAR': 'test'})
    assert result.stdout == 'XXXtestXXX'

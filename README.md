[![CI][]][1] [![PyPI][]][2] [![Python]][2]

[CI]: https://github.com/m000/jj2/actions/workflows/ci.yaml/badge.svg?branch=master
[1]: https://github.com/m000/jj2/actions/workflows/ci.yaml
[PyPI]: https://img.shields.io/pypi/v/jj2.svg
[2]: https://pypi.org/project/jj2/
[Python]: https://img.shields.io/badge/python-3.12%2B-blue.svg

# jj2 - Juiced Jinja2 command-line tool

jj2 (previously `jj2cli`, a fork of [j2cli]) is a command-line tool for
templating in shell-scripts, leveraging the [Jinja2] library. It supports
[several formats] for loading the context used for rendering the Jinja2
templates. Loading environment variables as rendering context is also supported.

> [!WARNING]
> jj2 is in beta. This means that you can expect each release to be usable, but
> before 1.0 you should expect occasional:
>
> - command-line option changes
> - history rewrites on the development branch (`master-next`)

If you find jj2 useful, we would love to hear from you! Please [open an issue]
for bugs, questions, ideas, or use cases that jj2 does not cover yet. Feedback
from users shapes what comes next.

[j2cli]: https://github.com/kolypto/j2cli
[Jinja2]: https://jinja.palletsprojects.com/
[several formats]: #supported-formats
[open an issue]: https://github.com/m000/jj2/issues

## Getting started

### Installation

``` sh
# Install jj2 as a standalone tool with uv:
$ uv tool install jj2
# Or install jj2 with pip:
$ pip install jj2
```

To run jj2 one time without installation, use `uvx`:

``` sh
$ uvx jj2 config.j2 config.json
```

To install the development branch, use its Git URL:

``` sh
$ uv tool install git+https://github.com/m000/jj2@master-next
```

In a clone of the repository, run jj2 in the project environment:

``` sh
$ uv run jj2 config.j2 config.json
$ uv run python -m jj2 config.j2 config.json
```

### Basic usage

``` sh
# Render the template config.j2 with the data in config.json.
# Write the result to the file config.
$ jj2 config.j2 config.json -o config

# Render the template with YAML data from stdin.
$ wget -O - http://example.com/config.yml | jj2 config.j2 :yaml
```

For more examples, see [docs/examples.md].

[docs/examples.md]: https://github.com/m000/jj2/blob/master/docs/examples.md

## Context data

### Supported formats

jj2 reads the context in these formats:

- [JSON][]: a data format that many programming languages use. It comes from
  JavaScript.
- [YAML][]: a data format that is easy for persons to read.
- [INI][]: the configuration file format of Windows.
- env: a file with [Unix-style] environment variable assignments, as in `.env`
  files.
- ENV: the environment variables of the jj2 process. This format does not read a
  file.

For an example of each format, see [docs/formats.md].

[JSON]: https://en.wikipedia.org/wiki/JSON
[YAML]: https://en.wikipedia.org/wiki/YAML
[INI]: https://en.wikipedia.org/wiki/INI_file
[Unix-style]: https://en.wikipedia.org/wiki/Environment_variable#Unix
[docs/formats.md]: https://github.com/m000/jj2/blob/master/docs/formats.md

### Context squashing

One of the main strengths of jj2 is that it is not limited to using a single
data file as context. Several data files—perhaps in different formats—can be
used to construct the rendering context. As the contents of the data files may
"overlap", jj2 *recursively squashes* their contents to produce the context that
will be used for rendering. The order of squashing is *from left to right*. That
is, the contents of a data file may be overridden by any data files specified
*after it* on the command line.

This example shows how jj2 squashes two files:

- The data in `a.json`:

  ``` json
  {"a": 1, "c": {"x": 2, "y": 3}}
  ```

- The data in `b.json`:

  ``` json
  {"b": 2, "c": {"y": 4}}
  ```

- The context for `jj2 template.j2 a.json b.json`:

  ``` json
  {"a": 1, "b": 2, "c": {"x": 2, "y": 4}}
  ```

A key with the value `null` is removed from the context. A YAML key with no
value is also removed.

### Loading data as a context subtree

By default, the data from each source is squashed into the top level of the
context. Sources with overlapping keys, or with many keys, such as the
environment variables, can instead be put under a key. Each data source is given
as a *data spec*:

    [dest=]path[:format]

- `path`: the data file. For stdin, use `-` or no path.
- `format`: the format of the data. It replaces the format of the file
  extension. For example: `settings.cfg:ini`.
- `dest`: the *context destination*. This is a key or a dotted key path. jj2
  puts the data under it. For example: `web=nginx.json` or `app.host=host.yaml`.
  jj2 uses the part before the first `=` as a destination only if it is a dotted
  name. Thus, a path such as `./a=b.json` also works.

If the top level of a source is a list or a single value, the source must have a
destination. For example: `items=list.json`. An empty YAML file gives no data.

jj2 expands a `~` at the start of the path. The shell does not always do this
after `dest=`: zsh does not do it by default, and bash does not do it after a
dotted key path.

| Data spec            | Where jj2 puts the data                                  |
|----------------------|----------------------------------------------------------|
| `nginx.json`         | at the top level                                         |
| `web=nginx.json`     | under `web`: `{{ web.hostname }}`                        |
| `app.host=host.yaml` | under `app.host`, merged with the other data under `app` |
| `settings.cfg:ini`   | at the top level, read as INI                            |
| `web=-:json`         | under `web`, read as JSON from stdin                     |
| `env=:ENV`           | under `env`, from the environment variables              |

> [!NOTE]
> The argument parser reads a data spec that starts with `-` as an option. For
> example: `-:json`. Write `:json` in its place, or put `--` before it:
> `jj2 config.j2 -- -:json`.

> [!TIP]
> By default, zsh does not complete a path after `dest=` when you push
> <kbd>Tab</kbd>. zsh reads `web=ngi` as one word. To complete after `=`, add
> `setopt magic_equal_subst` to your `~/.zshrc`. Or complete the path first, and
> then type `dest=` in front of it. bash completes after `=` without changes.

## Reference

`jj2` uses these arguments:

- `template`: the Jinja2 template file to render.
- `data`: one or more data specs, `[dest=]path[:format]`. Refer to [Loading data
  as a context subtree].

Options:

- `-f FORMAT`, `--fallback-format FORMAT`: the format of data that has no format
  in its data spec and no known file extension. The default is `ini`.
- `-I`, `--ignore-missing`: ignore data files that do not exist. Without this
  option, jj2 stops with an error.
- `-o outfile`: write the result to a file. Without this option, jj2 writes to
  stdout.
- `-U MODE`, `--undefined MODE`: what jj2 does with undefined variables:
  `strict` (the default), `normal` or `debug`. Refer to the [Jinja2 docs].
- `--no-compact`: keep the whitespace around Jinja2 blocks.
- `--filters filters.py ...`: load the top-level functions of one or more Python
  files as Jinja2 filters.
- `--tests tests.py ...`: load the top-level functions of one or more Python
  files as Jinja2 tests.
- `--customize custom.py`: load hooks from a Python file. The hooks change how
  jj2 sets up Jinja2. Use this option only if the other options are not
  sufficient. Refer to [Advanced customization].
- `-v`, `--verbose`: show more messages. Give the option more times for more
  messages.
- `-V`, `--version`: show the versions of jj2 and Jinja2.

> [!NOTE]
> `--filters` and `--tests` take all the arguments that follow them. This
> includes the template and the data. Put these options after the template and
> the data, or write them as `--filters=filters.py`.

To use the environment variables as data, use the `ENV` format. `:ENV` puts them
at the top level, and `env=:ENV` puts them under `env`.

To read a file with variable assignments, use the `env` format. For example,
make the file with `env > /tmp/file.env`.

[Loading data as a context subtree]: #loading-data-as-a-context-subtree
[Jinja2 docs]: https://jinja.palletsprojects.com/en/stable/api/#undefined-types
[Advanced customization]: #advanced-customization

## Extras

### Filters

For convenience, jj2 offers several additional Jinja2 filters that can be used
in your templates. These filters should help you avoid having to implement an
[advanced customization module] for many use cases.

For a list of the filters, see [docs/filters.md].

[advanced customization module]: #advanced-customization
[docs/filters.md]: https://github.com/m000/jj2/blob/master/docs/filters.md

### Advanced customization

jj2 offers several *hooks* that allow for more advanced customization of its
operation. With these hooks, you can:

- give more parameters to the Jinja2 environment.
- change the context before jj2 renders the template.
- add filters and tests.

For more information, see [docs/advanced.md].

[docs/advanced.md]: https://github.com/m000/jj2/blob/master/docs/advanced.md

## Features and roadmap

How jj2 compares with other Jinja2 command-line tools, as of December 2026:

|  | jj2 | [jinja2-cli] | [jinjanator] | [j2cli] |
|----|----|----|----|----|
| Latest release | [![jj2 on PyPI]][3] | [![jinja2-cli on PyPI]][4] | [![jinjanator on PyPI]][5] | 0.3.10 (2019) |
| Status | beta, active | stable; no release since 2026-04 | stable, active | archived (2024) |
| Python | 3.12 and later | 3.8 and later | 3.11 and later | 2 and 3 |
| Data files | many, [squashed] | many, deep merge | one | one |
| Data formats | JSON, YAML, INI, env, ENV | JSON, INI, env, querystring, TOML; YAML, XML, HJSON, JSON5 as extras | JSON, YAML, INI, dotenv; TOML, XML as plugins | JSON, YAML, INI, env |
| Format override | for each file: `data.cfg:ini` | one `-f` for all files | `-f` | `-f` |
| Data under a key | `web=nginx.json` | — | — | — |
| Environment variables | as data: `:ENV`, `env=:ENV`; `env()` | `environ()` | `env()`, `--import-env` | `env()`, `--import-env` |
| Values on the command line | planned: [\#9] | `-D key=value` | — | — |
| Template search paths | planned: [\#12] | `-I DIR` | — | — |
| Custom filters and tests | Python files | Python modules (`-F`), extensions (`-e`) | Python files, plugins | Python files |
| Customization | `--customize` hooks | Jinja2 options as flags | `--customize` hooks, plugins | `--customize` hooks |
| Dependency file for make | planned: [\#10] | — | — | — |
| Render a directory | planned: [\#18] | — | — | — |

The planned features are GitHub issues, grouped in [milestones]. If jj2 does not
do something that you need, [open an issue].

[jinja2-cli]: https://github.com/mattrobenolt/jinja2-cli
[jinjanator]: https://github.com/kpfleming/jinjanator
[j2cli]: https://github.com/kolypto/j2cli
[jj2 on PyPI]: https://img.shields.io/pypi/v/jj2
[3]: https://pypi.org/project/jj2/
[jinja2-cli on PyPI]: https://img.shields.io/pypi/v/jinja2-cli
[4]: https://pypi.org/project/jinja2-cli/
[jinjanator on PyPI]: https://img.shields.io/pypi/v/jinjanator
[5]: https://pypi.org/project/jinjanator/
[squashed]: #context-squashing
[\#9]: https://github.com/m000/jj2/issues/9
[\#12]: https://github.com/m000/jj2/issues/12
[\#10]: https://github.com/m000/jj2/issues/10
[\#18]: https://github.com/m000/jj2/issues/18
[milestones]: https://github.com/m000/jj2/milestones
[open an issue]: https://github.com/m000/jj2/issues

## Credits

jj2 is inspired by and builds on [kolypto/j2cli] and [mattrobenolt/jinja2-cli].

[kolypto/j2cli]: https://github.com/kolypto/j2cli
[mattrobenolt/jinja2-cli]: https://github.com/mattrobenolt/jinja2-cli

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

## jj2 features and roadmap

The following planned/implemented features differentiate jj2 from its upstreams.

- [x] Focus on modern Python (3.12 and later). This allows modernizing the
  codebase.
- [x] Switch to more modern tooling.
  - [x] [pytest] (to replace [nose])
  - [x] [ruff] (to replace [prospector])
  - [x] [uv] (to replace poetry and tox)
- [ ] Rendering of multiple templates using the same context in one go.
  Rendering a couple of dozen templates one by one is fairly slow. This should
  make the tool snappier to use, but also means that the command line interface
  will need to change.
- [ ] Template dependency analysis to allow better integration with tools like
  [make]. Such tools are otherwise oblivious to Jinja2 template
  inheritance/inclusion.
- [ ] Extended library of Jinja2 filters. This should allow using jj2 out of the
  box in a wider range of use cases.
- [x] Support of *context squashing* (see [below]), to eliminate the need to
  preprocess context data with external tools.

[pytest]: https://docs.pytest.org/
[nose]: https://nose.readthedocs.io/
[ruff]: https://docs.astral.sh/ruff/
[prospector]: https://prospector.landscape.io/en/master/
[uv]: https://docs.astral.sh/uv/
[make]: https://www.gnu.org/software/make/
[below]: #context-squashing

## Getting started

### Installation

``` sh
# as a standalone tool, with uv
$ uv tool install jj2
# or with pip
$ pip install jj2
```

To run jj2 once, without installing it:

``` sh
$ uvx jj2 config.j2 config.json
```

To try the development branch:

``` sh
$ uv tool install git+https://github.com/m000/jj2@master-next
```

In a checkout of the repository, run jj2 from the project environment:

``` sh
$ uv run jj2 config.j2 config.json
$ uv run python -m jj2 config.j2 config.json
```

### Basic usage

``` sh
# render config from template config.j2
$ jj2 config.j2 config.json -o config

# render using yaml data from stdin
$ wget -O - http://example.com/config.yml | jj2 config.j2 :yaml
```

For an extensive list of examples, see [docs/examples.md].

[docs/examples.md]: https://github.com/m000/jj2/blob/master/docs/examples.md

## Context data

### Supported formats

jj2 supports importing context from several different sources:

- [JSON][]: A language-independent data-serialization format, originally derived
  from JavaScript.
- [YAML][]: A data-serialization language, designed to be human-readable.
- [INI][]: Windows-style configuration files.
- env: [Unix-style] environment variable assignments, as in `.env` files.
- ENV: The environment variables of the jj2 process.

For examples with each supported format, see [docs/formats.md].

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

Here is a simple example illustrating how context squashing works:

- `a.json` contents:

  ``` json
  {"a": 1, "c": {"x": 2, "y": 3}}
  ```

- `b.json` contents:

  ``` json
  {"b": 2, "c": {"y": 4}}
  ```

- effective context when rendering with `a.json` and `b.json` (in that order):

  ``` json
  {"a": 1, "b": 2, "c": {"x": 2, "y": 4}}
  ```

A `null` value removes its key from the context. So does a YAML key without a
value.

### Loading data as a context subtree

By default, the data from each source is squashed into the top level of the
context. Sources with overlapping keys, or with many keys, such as the
environment variables, can instead be put under a key. Each data source is given
as a *data spec*:

    [dest=]path[:format]

- `path`: a data file, or `-` (or nothing) for stdin.
- `format`: overrides the format given by the file extension, e.g.
  `settings.cfg:ini`.
- `dest`: the *context destination*, a key or a dotted key path to put the data
  under, e.g. `web=nginx.json` or `app.host=host.yaml`. The part before the
  first `=` is a destination only if it is a dotted name, so a path like
  `./a=b.json` still works.

A source whose top level is a list or a single value, such as a JSON array,
needs a destination: `items=list.json`. An empty YAML file gives no data.

jj2 expands a leading `~` in the path itself, because shells do not always do it
after `dest=`: zsh never does by default, and bash does not after a dotted key
path.

| Data spec            | Where the data goes                                        |
|----------------------|------------------------------------------------------------|
| `nginx.json`         | the top level                                              |
| `web=nginx.json`     | under `web`: `{{ web.hostname }}`                          |
| `app.host=host.yaml` | under `app.host`, squashed with the other data under `app` |
| `settings.cfg:ini`   | the top level, read as INI                                 |
| `web=-:json`         | under `web`, read as JSON from stdin                       |
| `env=:ENV`           | under `env`, from the environment variables                |

> [!NOTE]
> A data spec that starts with `-`, such as `-:json`, looks like an option to
> the argument parser. Write it as `:json`, or put `--` before it:
> `jj2 config.j2 -- -:json`.

> [!TIP]
> In zsh, pressing <kbd>Tab</kbd> after `dest=` does not complete the path by
> default, because zsh treats `web=ngi` as a single word. Add
> `setopt magic_equal_subst` to your `~/.zshrc` to complete after `=`, or
> complete the path first and then add `dest=` in front of it. bash completes
> after `=` without any setup.

## Reference

`jj2` accepts the following arguments:

- `template`: Jinja2 template file to render.
- `data`: one or more data specs, `[dest=]path[:format]`. See [Loading data as a
  context subtree].

Options:

- `-f FORMAT`, `--fallback-format FORMAT`: format for data with no format in its
  data spec and no known file extension. The default is `ini`.
- `-I`, `--ignore-missing`: skip data files that do not exist, instead of
  stopping with an error.
- `-o outfile`: write the rendered template to a file, instead of stdout.
- `-U MODE`, `--undefined MODE`: the behaviour for undefined variables: `strict`
  (default), `normal` or `debug`. Refer to the [Jinja2 docs] for details.
- `--no-compact`: keep the whitespace around Jinja2 blocks.
- `--filters filters.py ...`: load the top-level functions of one or more Python
  files as Jinja2 filters.
- `--tests tests.py ...`: load the top-level functions of one or more Python
  files as Jinja2 tests.
- `--customize custom.py`: a Python file that implements hooks to fine-tune the
  jj2 behaviour. This is fairly advanced stuff, use it only if you really need
  to customize the way Jinja2 is initialized. See [Advanced customization] for
  more info.
- `-v`, `--verbose`: show more messages; repeat it for more.
- `-V`, `--version`: show the versions of jj2 and Jinja2.

> [!NOTE]
> `--filters` and `--tests` take all the files that follow them, including the
> template and the data. Put them after the template and the data, or use
> `--filters=filters.py`.

To use the environment variables as data, use the `ENV` format: `:ENV` puts them
in the top level, `env=:ENV` under `env`. The `env` format reads a file with
variable assignments instead, such as one made with `env > /tmp/file.env`.

[Loading data as a context subtree]: #loading-data-as-a-context-subtree
[Jinja2 docs]: https://jinja.palletsprojects.com/en/stable/api/#undefined-types
[Advanced customization]: #advanced-customization

## Extras

### Filters

For convenience, jj2 offers several additional Jinja2 filters that can be used
in your templates. These filters should help you avoid having to implement an
[advanced customization module] for many use cases.

See [docs/filters.md] for details on the available filters.

[advanced customization module]: #advanced-customization
[docs/filters.md]: https://github.com/m000/jj2/blob/master/docs/filters.md

### Advanced customization

jj2 offers several *hooks* that allow for more advanced customization of its
operation. This includes:

- passing additional keywords to the Jinja2 environment
- modifying the context before it is used for rendering
- registering custom filters and tests

See [docs/advanced.md] for details on advanced customization.

[docs/advanced.md]: https://github.com/m000/jj2/blob/master/docs/advanced.md

## Credits

jj2 is inspired by and builds on [kolypto/j2cli] and [mattrobenolt/jinja2-cli].

[kolypto/j2cli]: https://github.com/kolypto/j2cli
[mattrobenolt/jinja2-cli]: https://github.com/mattrobenolt/jinja2-cli

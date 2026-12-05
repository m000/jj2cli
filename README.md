[![CI](https://github.com/m000/jj2cli/actions/workflows/ci.yaml/badge.svg?branch=master)](https://github.com/m000/jj2cli/actions/workflows/ci.yaml)
[![PyPI](https://img.shields.io/pypi/v/jj2cli.svg)](https://pypi.org/project/jj2cli/)
[![Python](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://pypi.org/project/jj2cli/)
# jj2cli - Juiced Jinja2 command-line tool

jj2cli (previously `j2cli`) is a command-line tool for templating in
shell-scripts, leveraging the [Jinja2](http://jinja.pocoo.org/docs/)
library.
It supports [several formats](#supported-formats) for loading the context
used for rendering the Jinja2 templates. Loading environment variables as
rendering context is also supported.

> **Warning**
> jj2cli is in beta, on the way to a full spin-off from the
> [upstream][j2cli]. The aim is to keep each release usable. However,
> until the spin-off is complete you should expect:
>   - cli option changes
>   - history rewrites on the development branches
>   - no support for Python <3.12
>
> Having said that, you are welcome to use this branch and start an
> issue if you encounter any problems or have feedback.

## jj2cli features and roadmap

The following planned/implemented features differentiate jj2cli from
its upstreams.

- [x] Focus on modern Python (≥3.12). This allows modernizing the codebase.
- [x] Switch to more modern tooling.
  * [x] [pytest][pytest] (to replace [nose][nose])
  * [x] [ruff][ruff] (to replace [prospector][prospector])
  * [x] [uv][uv] (to replace poetry and tox)
- [ ] Rendering of multiple templates using the same context in one go.
      Rendering a couple of dozens template one-by-one is fairly slow.
      This should make the tool snappier to use, but also means that
      the command line interface will need to change.
- [ ] Template dependency analysis to allow better integration with tools
      like [make][make]. Such tools are otherwise oblivious to Jinja2 template
      inheritance/inclusion.
- [ ] Extended library of Jinja2 filters. This should allow using jj2cli
      out of the box in a wider range of use cases.
- [x] Support of *context squashing* (see [below](#context-squashing)),
      to eliminate the need to preprocess context data with external tools.

## Getting started

### Installation
The package is called `jj2cli`, and the command it installs is `jj2`.

```sh
# as a standalone tool, with uv
$ uv tool install jj2cli
# or with pip
$ pip install jj2cli
```

To run jj2 once, without installing it, tell `uvx` which package has the command:
```sh
$ uvx --from jj2cli jj2 config.j2 config.json
```

To try the development branch:
```sh
$ uv tool install git+https://github.com/m000/jj2cli@master-next
```

In a checkout of the repository, run jj2 from the project environment:
```sh
$ uv run jj2 config.j2 config.json
$ uv run python -m jj2cli config.j2 config.json
```

### Basic usage
```sh
# render config from template config.j2
$ jj2 config.j2 config.json -o config

# render using yaml data from stdin
$ wget -O - http://example.com/config.yml | jj2 config.j2 -:yaml
```

For an extensive list of examples, see [docs/examples.md](https://github.com/m000/jj2cli/blob/master/docs/examples.md).

## Context data

### Supported formats
jj2cli supports importing context from several different sources:
  
  * [JSON][json]: A language-independent data-serialization format, originally derived
    from JavaScript.
  * [YAML][yaml]: A data-serialization language, designed to be human-readable.
  * [INI][ini]: Windows-style configuration files.
  * env: Simple [unix-style][ini] environment variable assignments.

For examples with each supported format, see [docs/formats.md](https://github.com/m000/jj2cli/blob/master/docs/formats.md).

### Context squashing
One of the main strengths of jj2cli is that it is not limited to using a single
data file as context. Several data files—perhaps in different formats—can be
used to construct the rendering context.
As the contents of the data files may "overlap", jj2cli *recursively squashes*
their contents to produce the context that will be used for rendering.
The order of squashing is *from left to right*. I.e. the contents of a data file
may be overriden by any data files specified *after it* on the command line.

Here is a simple example illustrating how context squashing works:

  * `a.json` contents:
     ```json
     {"a": 1, "c": {"x": 2, "y": 3}}
     ```
  * `b.json` contents:
     ```json
     {"b": 2, "c": {"y": 4}}
     ```
  * effective context when rendering with `a.json` and `b.json` (in that order):
     ```json
     {"a": 1, "b": 2, "c": {"x": 2, "y": 4}}
     ```

### Loading data as a context subtree
By default, the data from each source is squashed into the top level of the
context. Sources with overlapping keys, or with many keys, such as the
environment variables, can instead be put under a key. Each data source is
given as a *data spec*:

    [dest=]path[:format]

  * `path`: a data file, or `-` (or nothing) for stdin.
  * `format`: overrides the format given by the file extension, e.g. `settings.cfg:ini`.
  * `dest`: the *context destination*, a key or a dotted key path to put the data
    under, e.g. `web=nginx.json` or `app.host=host.yaml`. The part before the first
    `=` is a destination only if it is a dotted name, so a path like `./a=b.json`
    still works.

A source whose top level is a list or a single value, such as a JSON array,
needs a destination: `items=list.json`. An empty YAML file gives no data.

jj2 expands a leading `~` in the path itself, because shells do not always do
it after `dest=`: zsh never does by default, and bash does not after a dotted
key path.

| Data spec | Where the data goes |
|---|---|
| `nginx.json` | the top level |
| `web=nginx.json` | under `web`: `{{ web.hostname }}` |
| `app.host=host.yaml` | under `app.host`, squashed with the other data under `app` |
| `settings.cfg:ini` | the top level, read as INI |
| `web=-:json` | under `web`, read as JSON from stdin |
| `env=:ENV` | under `env`, from the environment variables |

> [!TIP]
> In zsh, pressing <kbd>Tab</kbd> after `dest=` does not complete the path by
> default, because zsh treats `web=ngi` as a single word. Add
> `setopt magic_equal_subst` to your `~/.zshrc` to complete after `=`, or
> complete the path first and then add `dest=` in front of it. bash completes
> after `=` without any setup.


## Reference
`jj2` accepts the following arguments:

* `template`: Jinja2 template file to render
* `data`: one or more data specs, `[dest=]path[:format]`.
    See [Loading data as a context subtree](#loading-data-as-a-context-subtree).

Options:

* `--format, -f`: format for the data file. The default is `?`: guess from file extension.
* `--import-env VAR, -e EVAR`: import all environment variables into the template as `VAR`.
    To import environment variables into the global scope, give it an empty string: `--import-env=`.
    (This will overwrite any existing variables!)
* `-o outfile`: Write rendered template to a file
* `--undefined={strict, normal, debug}`: Specify the behaviour of jj2 for undefined
    variables. Refer to [Jinja2 docs][jinja2-undefined] for details.
* `--filters filters.py`: Load custom Jinja2 filters and tests from a Python file.
    Will load all top-level functions and register them as filters.
    This option can be used multiple times to import several files.
* `--tests tests.py`: Load custom Jinja2 filters and tests from a Python file.
* `--customize custom.py`: A Python file that implements hooks to fine-tune the jj2cli behavior.
    This is fairly advanced stuff, use it only if you really need to customize the way Jinja2 is initialized.
    See [Customization](#customization) for more info.

There is some special behavior with environment variables:

* When `data` is not provided (data is `-`), `--format` defaults to `env` and thus reads environment variables
* When `--format=env`, it can read a special "environment variables" file made like this: `env > /tmp/file.env`

## Extras

### Filters
For convenience, jj2cli offers several additional Jinja2 filters that can be used
in your templates. These filters should help you avoid having to implement an 
[advanced customization module](#advanced-customization) for many use cases.

See [docs/filters.md](https://github.com/m000/jj2cli/blob/master/docs/filters.md) for details on the available filters.

### Advanced customization
jj2cli offers several *hooks* that allow for more advanced customization of its
operation. This includes:

  * passing additional keywords to Jinja2 environment
  * modifying the context before it's used for rendering
  * registering custom filters and tests

See [docs/advanced.md](https://github.com/m000/jj2cli/blob/master/docs/advanced.md) for details on advanced customization.

## Credits
jj2cli is inspired by and builds on [kolypto/j2cli][j2cli] and
[mattrobenolt/jinja2-cli][jinja2-cli] tools.

[docker]: http://www.docker.com/
[env]: https://en.wikipedia.org/wiki/Environment_variable#Unix
[ini]: https://en.wikipedia.org/wiki/INI_file
[j2cli]: https://github.com/kolypto/j2cli
[jinja2-cli]: https://github.com/mattrobenolt/jinja2-cli
[jinja2-undefined]: https://jinja.palletsprojects.com/en/2.10.x/api/#undefined-types
[json]: https://en.wikipedia.org/wiki/JSON
[make]: https://www.gnu.org/software/make/
[nose]: https://nose.readthedocs.io/
[prospector]: https://prospector.landscape.io/en/master/
[pytest]: https://docs.pytest.org/
[ruff]: https://docs.astral.sh/ruff/
[uv]: https://docs.astral.sh/uv/
[yaml]: https://en.wikipedia.org/wiki/YAML

## Unreleased
* Change: YAML data is loaded with PyYAML's SafeLoader. `!!python/` tags are
  an error.
* Fix: `--fallback-format` accepts `yml`, as data specs do.

## 0.7.0b1 (2026-12-06)
* Project renamed to jj2: the package on PyPI, the Python package and the
  GitHub repository. jj2cli 0.6.0b2 is a transitional package that installs
  jj2. Install with `uv tool install jj2`, or run once with `uvx jj2`.
* Change: One command, `jj2`. The `j2` alias and the unfinished `jj2dep` are
  gone. `python -m jj2` also works.
* Change: Data specs are now `[dest=]path[:format]`. The context destination
  works, and may be a dotted key path (`app.host=host.yaml`). A leading `~` in
  the path is expanded. An unknown format is an error.
* Change: env files are read with python-dotenv: quoted values, `export`, and
  comments work as in other `.env` tools. `${VAR}` is not expanded.
* Change: A `null` value, or a YAML key without a value, removes the key from
  the context. When a dict and a non-dict meet in a merge, `-v` shows a
  warning with the key path.
* Change: Errors in the input are one line on stderr (`jj2: error: ...`), with
  the template file and line for errors while rendering. `-vvv` shows the
  traceback. Exit codes: 0 for success, `-h` and `--version`; 1 for errors;
  2 for usage errors.
* Fix: `--filters`, `--tests` and `--customize` work on Python 3.15.
* Fix: An empty YAML file gives no data. A list or a scalar without a context
  destination gives a clear error.
* Fix: Data files are closed after reading.
* Change: Python 3.12 to 3.15 are supported. The project uses uv for
  packaging and development.

## 0.5.0 (2021-05-31)
* Project spun-off, renamed to jj2cli. Version bumped-up to 0.5.0 to
  show parity plus a few extra features. Future changes to version will
  not have any significance regarding to the parent j2cli project.
* New: Support for multiple input files, squashed in a single context prior
  to rendering.
* New: Support for using *data-specs* to describe input files.
  - Allows mixing/matching different input formats.
  - Allows attaching input format in a specific location of the context.
  - Support for list-formatted inputs via aforementioned attaching.
* New: `--ignore-missing`/`-I` flag, for ignoring  non-existing input files.
* Change: `--undefined`/`-U` now allows you to set the behaviour of Jinja2
  for undefined variables.
* Change: `--fallback-format`/`-f` now sets the *fallback* format, rather than
  forcing the use of a specific format. Forcing a specific format can be
  achieved via *data-specs*.
* Change: Currently only Python 3.8 and 3.9 are supported. The goal is to
  eventually support Python >=3.6 and Python 2.7.

## 0.3.12 (2019-08-18)
* Fix: use `env` format from stdin

## 0.3.10 (2019-06-07)
* New: `env()` is now available as a function
* New: can now customize the `Environment` object
* Fixed documentation

## 0.3.9 (2019-06-04)
* New: customize.py that lets you customize :)
* Fixed a bug with setup.py and yaml

## 0.3.8 (2019-04-29)
* Enabled Jinja2 extensions: i18n, do, loopcontrols

## 0.3.7 (2019-04-23)
* The new `{{ VAR_NAME |env }}` filter lets you use environment variables in every template.

## 0.3.6 (2019-03-21)
* Fixed support for Python 2.6
* Dropped Python 2.6 from unit-tests~~~~
* Fixed a warning issued by PyYAML.
  See [issue #33](https://github.com/kolypto/j2cli/issues/33)

## 0.3.5 (2019-01-03)
* New option: `--undefined` that allows undefined variables
* Fix: unicode support in environment variables

## 0.3.4 (2018-12-26)
* `-o outfile` option writes to a file

## 0.3.3
* Python 3 support.
  Supported versions: 2.6, 2.7, 3.6, 3.7
* New CLI option: `--import-env` that imports environment variables into the template
* New options: `--filters` and `--tests` that import custom Jinja2 filters from a Python file
* Fix: trailing newline is not removed anymore
* Fix: env vars with "=" in values are now parsed correctly
* Fix: now unicode templates & contexts are fully supported

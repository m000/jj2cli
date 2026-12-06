# CLAUDE.md

## Commit messages

Subject line:

    <area>: <Summary>.

### Area

- The area names the part of the project that changes, in lowercase: a module or file
  (`parsers`, `filters`, `cli`, `render`, `changelog`), or a topic (`packaging`, `tooling`,
  `tests`, `docs`).
  - `packaging`: what users install. Project metadata, build backend, dependencies,
    lock files (`uv.lock`), versioning, releases.
  - `tooling`: what developers use. Makefile, CI workflows, linter and test-runner
    configuration.
  - `tooling/ai`: configuration and instructions for AI agents: `CLAUDE.md`, `AGENTS.md`,
    `.claude/`. Code written with the help of an agent takes the area of the code.
  - `linting`: code changes made for ruff's rules, by its fixes or by hand. The ruff
    configuration itself is `tooling`.
  - `linting/style`: formatting only, as `ruff format`, the Markdown formatting and the
    whitespace hooks do it, with no change in behaviour.
- `/` makes an area more specific, like a directory path: `tooling/ci`, `docs/readme`,
  `cli/options`. Do not use `/` to combine two areas.
- When a change touches several parts, use the area of the part whose change is the reason
  for the commit. When a change has two independent reasons, split it into two commits.
- `refactor` is an area for a kind of change. It is useful while the project is reworked, and
  will probably be needed less later. Use it only when the commit changes where code is or what
  it is called, and nothing that a user or a test can see:
  - it moves, renames, splits or joins modules, functions or classes, and updates the
    imports and references to match;
  - the tests pass before and after, with changes only to their imports or paths;
  - jj2 gives the same output for the same input.

  Put a bug fix or behaviour change found during a refactor in a separate commit, with the
  area of the part it changes.
- For a planned series of commits, number them after the area:
  `refactor: [1/4] Renamed cli.py to render.py.`

### Summary

- Start with a capital letter, use the past tense ("Added", "Fixed", "Removed", "Updated",
  "Renamed"), and end with a period. Keep the subject under 72 characters.
- Two or three short sentences are acceptable:
  `cli/options: Grouped options in categories. More readable help output.`
- When a change alters behaviour that users see, say so in the subject:
  `cli: Made data spec parsing more robust. Change of data spec behaviour!`
- Leave messages that tools write (`Revert "..."`, `Merge branch ...`) as they are.

Do not use the imperative mood ("Add", "Fix"). This project considers it an artifact of
development where patches go to mailing lists, as in git and Linux. There, a maintainer reads
a message before the patch is applied, so the message says what the patch will do. This project
does not work that way. Here a commit already exists when people read it, so the log is a record
of what was done, and the past tense fits it.

### Body

Add a body when the reason for the change is not obvious from the subject.

- Leave one blank line after the subject. Wrap lines at 72 characters.
- Explain why the change was made and what behaviour changes. Do not describe the diff line by line.
- Write lists with a 4-space indent and `-`.

### References

A commit message must make sense to a reader who has only the repository. Do not refer to
labels or names from local notes (for example, the `wip/` directory) or from the discussion
in a work session. Describe the problem in the message, or refer to a GitHub issue
(`Fixes #12`).

### Fixups

Do not make placeholder commits (`x`, `f`, `wip`). To correct an earlier commit,
use `git commit --fixup=<sha>` and squash it with `git rebase --autosquash` before pushing.

Pushed commits may be rewritten and force-pushed (`git push --force-with-lease`), except a
commit that a release tag points to and the commits before it. A rewrite must not leave a
release tag off the branch it was released from.

### Changelog

Collect the entries for `CHANGELOG.md` in one floating commit,
`changelog: Added the unreleased changes.`, under the heading `## Unreleased`. This keeps
the log free of one commit per entry.

- Keep the floating commit last on the branch. Fold each new entry into it with
  `git commit --fixup` and `git rebase --autosquash`, and move it after new commits.
- At a release, replace `## Unreleased` with the version and date. The commit is then
  frozen, and the next entry starts a new floating commit.

### Branches

- `master-next` is the development branch. New commits go there, and it may be
  force-pushed (see Fixups).
- `master` is the latest release, and the default branch on GitHub. At a release,
  fast-forward it to the release commit: `git push origin <tag>^{commit}:master`.
  Never force-push it.

### git blame

List a commit in `.git-blame-ignore-revs` when all its changes are made by a tool and keep
the behaviour: `ruff format`, the Markdown formatting (`make markdown-fmt-all`), the
whitespace hooks (`trailing-whitespace`, `end-of-file-fixer`), and ruff's safe fixes
(`ruff check --fix`, without `--unsafe-fixes`). `git blame` then shows who wrote each line
before. Do not list commits with unsafe or manual fixes.

## Code style

ruff checks and formats the code (`make check`). Install the git hooks once with
`make hooks`: prek then runs ruff and the whitespace hooks on each commit. The hooks are in
`[tool.prek]` in `pyproject.toml`.

- Import rarely used helper modules whole, and name them at the call site:
  `import itertools`, then `itertools.chain(...)`; the same for `functools`. Import common
  names directly: `from pathlib import Path`, `from dataclasses import dataclass`.
- Prefer `match` to chains of `if`/`elif` or nested `if`s where possible. When the cases do
  not cover all values, end with a catch-all case that raises `NotImplementedError`, marked
  `# pragma: nocover` so that coverage does not count it (one word, so it is easy to grep):

      match fmt:
          case 'json':
              data = json.load(stream)
          case 'yaml' | 'yml':
              data = yaml_load(stream)
          case _:  # pragma: nocover
              raise NotImplementedError(fmt)

- Use the walrus operator (`:=`) where possible, so that a value used by an `if` does not
  need its own line before it: `if (m := pattern.match(text)) is not None:`.
- Mark code that is not obvious with an `NB:` comment: code that depends on a less commonly
  used feature, or where it is not clear how or why it works. Indent continuation lines, and
  link to documentation when it helps:

      # NB: pytest.param() bundles the values of one case with its id. Each item in
      #   the argvalues list of parametrize can be a pytest.param() instead of a
      #   plain tuple of values, so no separate ids= list is needed.
      #   See: https://docs.pytest.org/en/stable/example/parametrize.html

- Mark code with a known shortcoming with an `XXX:` comment, as a marker for a future fix.
  Describe the problem, and the condition under which it is resolved and the marker can be
  removed:

      # XXX: Reads the whole data file into memory. Remove this marker when data
      #   files are parsed as streams.

## Markdown

Format Markdown files with pandoc 3.9 or later, through make: `make markdown-fmt/<file>`
for one file, or `make markdown-fmt-all` for the files in `MARKDOWN_FILES` in the Makefile.

## Tests

The suite uses pytest. Run it with `make test`, or `make test-all` for all supported Python
versions.

### Layout

    tests/
        conftest.py     # fixtures for all tests
        helpers.py      # helper functions for test files
        resources/      # shared inputs and expected outputs
        e2e/            # end-to-end tests
            conftest.py # the jj2 fixture
        unit/           # unit tests

- Tests are in `tests/`, outside the package. Test files do not import each other. Shared
  fixtures go in a `conftest.py`. Shared helper functions go in `tests/helpers.py`: pytest
  puts `tests/` on `sys.path`, so test files can import it (`from helpers import cases`).
- pytest runs with `--import-mode=importlib`, so the test directories have no `__init__.py`,
  and `e2e/` and `unit/` can have files with the same name.
- End-to-end tests (`tests/e2e/`) run jj2 through the `jj2` fixture, and do not import
  jj2 modules. Name their files after the behaviour they test: `test_formats.py`,
  `test_customize.py`.
- Unit tests (`tests/unit/`) test one module and do not run the CLI. Name their files after
  the module: `test_<module>.py`.
- Write inputs of a few lines inline in the test, to `tmp_path`. Put inputs that several
  tests use, realistic templates, and expected outputs (golden files) in `tests/resources/`.

### Style

- Use test functions, `assert` and fixtures. Do not use `unittest.TestCase` or `setUp`.
- Test one case per test. For a set of similar cases, use `@pytest.mark.parametrize`, not a
  loop or several cases in one function.
- Give the cases readable ids with `cases()` from `tests/helpers.py`, which keeps each id
  next to its values: `cases(plain=('word', 'word'), with_space=('a b', "'a b'"))`. `_` in
  a keyword becomes `-` in the id (`with-space`); use a dict for ids that must keep `_`.
  Do not use separate `ids=` lists. Plain values are enough when they are their own ids:
  `parametrize('option', ['-I', '--ignore-missing'])`.
- Check exceptions with `pytest.raises(SomeError, match=...)`.
- Do not change global state by hand (`os.chdir`, `os.environ`, `sys.stdin`). Use the
  fixtures below, which undo their changes when the test ends.

### Fakes and mocks

- Prefer real inputs to fakes: files in `tmp_path`, environment variables, a `PATH` that
  points to a directory with test executables.
- Use `monkeypatch` to change state: environment variables, the current directory, stdin,
  or an attribute set to a real value.
- Use `mocker` (`pytest-mock`) to check calls: `mocker.spy` to keep the real function,
  `mocker.patch(..., autospec=True)` to replace it.
- Do not use `unittest.mock.patch` directly.

### Bug fixes

- Put a bug fix and the test that shows the bug in the same commit. The test must fail
  without the fix; say so in the commit body.

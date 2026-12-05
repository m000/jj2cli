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

### Fixups

Do not make placeholder commits (`x`, `f`, `wip`). To correct an earlier commit,
use `git commit --fixup=<sha>` and squash it with `git rebase --autosquash` before pushing.

## Code style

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

UV ?= uv
PANDOC ?= pandoc

# Python versions for test-all. Keep in sync with the CI matrix and the classifiers.
PYTHON_TEST_VERSIONS ?= 3.12 3.13 3.14 3.15
PYTHON_TEST_TARGETS = $(addprefix test-,$(PYTHON_TEST_VERSIONS))

.PHONY: help sync hooks test test-cov test-all lint format format-check markdown-fmt-all check build clean FORCE

help:			##- Show this help.
	@sed -e '/#\{2\}-/!d; s/\\$$//; s/:[^#\t]*/:/; s/#\{2\}- *//' $(MAKEFILE_LIST)

sync:			##- Create or update the development environment.
	$(UV) sync

hooks:			##- Install the git hooks ([tool.prek] in pyproject.toml).
	$(UV) run prek install

test:			##- Run the test suite.
	$(UV) run pytest

test-cov:		##- Run the test suite with a coverage report.
	$(UV) run pytest --cov=jj2 --cov-report=term-missing

# Pattern rules do not apply to .PHONY targets, so test-% uses FORCE instead.
test-%: FORCE		##- Run the tests on Python version %, e.g. make test-3.13.
	$(UV) run --isolated -p $* pytest -q

test-all: $(PYTHON_TEST_TARGETS)		##- Run the tests on all PYTHON_TEST_VERSIONS (parallel: make -j -O test-all).

lint:			##- Run the linter.
	$(UV) run ruff check

format:			##- Format the code.
	$(UV) run ruff format

format-check:		##- Check the code format without changes.
	$(UV) run ruff format --check

# Markdown files that markdown-fmt-all formats.
MARKDOWN_FILES = README.md $(wildcard docs/*.md)

# NB: pandoc indents reference definitions by two spaces. After a list, that makes
#   them part of the last item, and the next run turns the list loose. The sed
#   removes the indent, so that a second run changes nothing. The empty line before
#   endef ends each expansion with a newline, so that the recipe lines of several
#   calls stay separate.
define markdown_fmt
$(PANDOC) -f gfm -t gfm --reference-links --reference-location=section \
	--wrap=auto --columns=80 -o $(1).tmp $(1)
sed -E 's/^  (\[[^]]+\]: )/\1/' $(1).tmp > $(1)
rm $(1).tmp

endef

# NB: The pattern contains a /, so make matches it against the full path. Without
#   it (markdown-fmt-%), make removes the directory before matching, and
#   markdown-fmt-docs/x.md has no rule.
markdown-fmt/%: FORCE		##- Format a Markdown file with pandoc, e.g. make markdown-fmt/README.md.
	$(call markdown_fmt,$*)

markdown-fmt-all: $(addprefix markdown-fmt/,$(MARKDOWN_FILES))	##- Format the files in MARKDOWN_FILES.

check: lint format-check test	##- Run the linter, the format check and the tests.

build:			##- Build the sdist and the wheel into dist/.
	$(UV) build

clean:			##- Remove build and test artifacts.
	rm -rf build/ dist/ .pytest_cache/ .ruff_cache/ .coverage htmlcov/

FORCE:

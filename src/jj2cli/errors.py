"""Errors that jj2 reports as one line, without a traceback."""

import traceback
from pathlib import Path

import jinja2


class JJ2Error(Exception):
    """An error in the user's input, with a message that says where and what."""


def template_line(exc: BaseException) -> str | None:
    """`file:line` of the innermost template code in the traceback of `exc`, or None."""
    # NB: Jinja rewrites the tracebacks of errors while rendering, so that template
    #   code shows up as frames of the template file, at the template line. Their
    #   globals hold __jinja_exception__. The docs do not describe this; see
    #   rewrite_traceback_stack() and fake_traceback() in the source:
    #   https://github.com/pallets/jinja/blob/main/src/jinja2/debug.py
    frames = [
        (frame.f_code.co_filename, line)
        for frame, line in traceback.walk_tb(exc.__traceback__)
        if '__jinja_exception__' in frame.f_globals
    ]
    if not frames:
        return None
    path, line = Path(frames[-1][0]), frames[-1][1]
    if path.is_relative_to(Path.cwd()):
        path = path.relative_to(Path.cwd())
    return f'{path}:{line}'


def error_message(exc: BaseException) -> str | None:
    """The one-line message for an error in the user's input, or None for others."""
    match exc:
        case JJ2Error():
            message = str(exc)
        case jinja2.TemplateSyntaxError():
            message = f'{exc.name or exc.filename}:{exc.lineno}: {exc.message}'
        # NB: TemplateNotFound is also an OSError, so it must come before OSError.
        case jinja2.TemplateNotFound():
            message = f'{exc.name}: template not found'
        case _ if (where := template_line(exc)) is not None:
            # Undefined variables and other template errors speak for themselves;
            # Python errors from template code get their type.
            kind = '' if isinstance(exc, jinja2.TemplateError) else f'{type(exc).__name__}: '
            message = f'{where}: {kind}{exc}'
        case jinja2.TemplateError():
            message = str(exc)
        case OSError() if exc.filename is not None:
            message = f'{exc.filename}: {exc.strerror}'
        case OSError():
            message = str(exc)
        case _:
            message = None
    return message

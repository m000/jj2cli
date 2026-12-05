"""Errors that jj2 reports as one line, without a traceback."""

import jinja2


class JJ2Error(Exception):
    """An error in the user's input, with a message that says where and what."""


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
        case jinja2.TemplateError():
            message = str(exc)
        case OSError() if exc.filename is not None:
            message = f'{exc.filename}: {exc.strerror}'
        case OSError():
            message = str(exc)
        case _:
            message = None
    return message

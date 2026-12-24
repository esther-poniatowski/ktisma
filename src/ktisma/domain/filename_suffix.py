"""Grammar of a filename suffix, the template that names the output of a build.

A build fills the template with the stem of its source and the name of its variant, empty in a
build without a variant, and appends the result to the name of the output. The template holds
literal text, the escaped braces `{{` and `}}`, and the replacement fields `{stem}` and
`{variant}`, each with an optional format specification. A field admits no conversion: `!r` and
`!a` would put quote characters into the name of the output, and `!s` changes no string. The
fields are read from the template, so that the verdict holds for every stem and every variant.
"""

from __future__ import annotations

import re
import string
from typing import Optional

FILENAME_SUFFIX_FIELDS: frozenset[str] = frozenset({"stem", "variant"})


def filename_suffix_error(template: str) -> Optional[str]:
    """Return why a filename suffix is rejected, or `None` when it is accepted.

    The reason is a predicate on the template, such as `contains the positional field {0}`.
    """
    try:
        fields = [
            (name, conversion, spec or "")
            for _, name, spec, conversion in string.Formatter().parse(template)
            if name is not None
        ]
    except ValueError as exc:
        return f"is not a valid format string ({exc})"
    for name, conversion, spec in fields:
        if name not in FILENAME_SUFFIX_FIELDS:
            return _field_name_error(name)
        if conversion is not None:
            return f"contains the conversion '!{conversion}'"
        # A nested field, and an escaped brace, would make the specification depend on a value.
        if "{" in spec or "}" in spec:
            return f"contains a brace in the format specification {spec!r}"
        try:
            # A stem and a variant are strings, and whether a string accepts a specification
            # does not depend on its characters: the empty string stands for every value.
            format("", spec)
        except ValueError as exc:
            return f"contains a format specification that a string rejects ({exc})"
    return None


def _field_name_error(name: str) -> str:
    """Return why the replacement field `name` is not a field of a filename suffix."""
    head = re.split(r"[.\[]", name, maxsplit=1)[0]
    if head in FILENAME_SUFFIX_FIELDS:
        return f"accesses an attribute or an index in the field {{{name}}}"
    if head == "" or head.isdigit():
        return f"contains the positional field {{{name}}}"
    return f"contains the unknown placeholder {{{head}}}"

# SPDX-FileCopyrightText: 2023-present Massimiliano Pippi <mpippi@gmail.com>
#
# SPDX-License-Identifier: MIT

from jinja2 import TemplateSyntaxError, nodes
from jinja2.ext import Extension

from banks.types import chat_message_from_text
from banks.utils import ensure_environment_sentinel, sentinel_from_context

SUPPORTED_TYPES = ("system", "user", "assistant")


class ChatExtension(Extension):
    """
    `chat` can be used to render prompt text as structured ChatMessage objects.

    Example:
        ```
        {% chat role="system" %}
        You are a helpful assistant.
        {% endchat %}
        ```
    """

    # a set of names that trigger the extension.
    tags = {"chat"}  # noqa

    def __init__(self, environment):
        super().__init__(environment)
        ensure_environment_sentinel(environment)

    def parse(self, parser):
        # We get the line number of the first token for error reporting
        lineno = next(parser.stream).lineno

        # Gather tokens up to the next block_end ('%}')
        gathered = []
        while parser.stream.current.type != "block_end":
            gathered.append(next(parser.stream))

        # If all has gone well, we will have one triplet of tokens:
        #   (type='name, value='role'),
        #   (type='assign', value='='),
        #   (type='string', value='user'),
        # Anything else is a parse error
        error_msg = f"Invalid syntax for chat attribute, got '{gathered}', expected role=\"value\""
        try:
            attr_name, attr_assign, attr_value = gathered  # pylint: disable=unbalanced-tuple-unpacking
        except ValueError:
            raise TemplateSyntaxError(error_msg, lineno) from None

        # Validate tag attributes
        if attr_name.value != "role" or attr_assign.value != "=":
            raise TemplateSyntaxError(error_msg, lineno)

        if attr_value.value not in SUPPORTED_TYPES:
            types = ", ".join(SUPPORTED_TYPES)
            msg = f"Unknown role type '{attr_value.value}', use one of ({types})"
            raise TemplateSyntaxError(msg, lineno)

        # Pass the render context and the role name to the CallBlock node
        args: list[nodes.Expr] = [nodes.ContextReference(), nodes.Const(attr_value.value)]

        # Message body
        body = parser.parse_statements(("name:endchat",), drop_needle=True)

        # Build messages list
        return nodes.CallBlock(self.call_method("_store_chat_messages", args), [], [], body).set_lineno(lineno)

    def _store_chat_messages(self, context, role, caller):
        """
        Helper callback.
        """
        render_sentinel = sentinel_from_context(context)
        cm = chat_message_from_text(role=role, content=caller(), render_sentinel=render_sentinel)
        # The sentinel marks this line as coming from a `chat` tag, so that template data
        # rendering to a JSON message can't pick its own role. `model_dump_json` escapes
        # newlines, so the content can't break out onto a line of its own either.
        return render_sentinel + cm.model_dump_json(exclude_none=True) + "\n"

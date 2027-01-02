from banks.filters import tool
from banks.types import Tool


def test_tool(jinja_context, sentinel):
    def my_tool_function(myparam: str):
        """Description of the tool.

        Args:
            myparam (str): description of the parameter

        """
        pass

    tool_dump = tool(jinja_context, my_tool_function)
    assert tool_dump.startswith(sentinel)
    t = Tool.model_validate_json(tool_dump.removeprefix(sentinel))
    assert t.model_dump() == {
        "type": "function",
        "function": {
            "name": "my_tool_function",
            "description": "Description of the tool.\n\nArgs:\n    myparam (str): description of the parameter",
            "parameters": {
                "type": "object",
                "properties": {"myparam": {"type": "string", "description": "description of the parameter"}},
                "required": ["myparam"],
            },
        },
        "import_path": "tests.test_tool.test_tool.<locals>.my_tool_function",
    }


def test_tool_with_defaults(jinja_context, sentinel):
    def my_tool_function(myparam: str = ""):
        """Description of the tool.

        Args:
            myparam (str): description of the parameter

        """
        pass

    tool_dump = tool(jinja_context, my_tool_function)
    assert tool_dump.startswith(sentinel)
    t = Tool.model_validate_json(tool_dump.removeprefix(sentinel))
    assert t.model_dump() == {
        "type": "function",
        "function": {
            "name": "my_tool_function",
            "description": "Description of the tool.\n\nArgs:\n    myparam (str): description of the parameter",
            "parameters": {
                "type": "object",
                "properties": {"myparam": {"type": "string", "description": "description of the parameter"}},
                "required": [],
            },
        },
        "import_path": "tests.test_tool.test_tool_with_defaults.<locals>.my_tool_function",
    }


def test_from_callable_with_postponed_annotations():
    namespace: dict = {}
    source = """
from __future__ import annotations

def get_weather(city: str, days: int = 1) -> str:
    return city
"""
    exec(compile(source, "<postponed>", "exec"), namespace)  # noqa: S102

    tool = Tool.from_callable(namespace["get_weather"])

    assert tool.function.parameters.properties["city"].type == "string"
    assert tool.function.parameters.properties["days"].type == "integer"
    assert tool.function.parameters.required == ["city"]


def test_from_callable_with_postponed_annotations_unresolved_return():
    namespace: dict = {}
    source = """
from __future__ import annotations

def get_weather(city: str, days: int = 1) -> MissingResult:
    return city
"""
    exec(compile(source, "<postponed-unresolved-return>", "exec"), namespace)  # noqa: S102

    tool = Tool.from_callable(namespace["get_weather"])

    assert tool.function.parameters.properties["city"].type == "string"
    assert tool.function.parameters.properties["days"].type == "integer"
    assert tool.function.parameters.required == ["city"]

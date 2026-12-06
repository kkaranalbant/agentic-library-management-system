import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from app.agent import agent as graph_module
from app.agent.agent import MAX_MODEL_CALLS, build_agent
from app.agent.custom_context import UserContext


def tool_call(name, call_id="call-1", **args):
    return {"name": name, "args": args, "id": call_id}


class ScriptedModel:
    def __init__(self, *replies):
        self.replies = iter(replies)
        self.inputs = []

    def bind_tools(self, tools):
        self.tools = {tool.name: tool for tool in tools}
        return self

    def invoke(self, messages):
        self.inputs.append(messages)
        reply = next(self.replies)
        if isinstance(reply, Exception):
            raise reply
        return reply


def request(graph, content, thread_id="test"):
    return graph.invoke(
        {"messages": [HumanMessage(content=content)]},
        {"configurable": {"thread_id": thread_id}, "recursion_limit": 40},
        context=UserContext(5),
    )


def test_model_cannot_batch_mutations():
    model = ScriptedModel(
        AIMessage(
            content="",
            tool_calls=[
                tool_call("borrow_book", "one", book_id=1),
                tool_call("unborrow_book", "two", book_id=2),
            ],
        ),
        AIMessage(content="Which operation do you want?"),
    )
    result = request(build_agent(InMemorySaver(), model), "Manage both books")
    errors = [message for message in result["messages"] if isinstance(message, ToolMessage)]
    assert len(errors) == 2
    assert all(message.status == "error" for message in errors)
    assert "__interrupt__" not in result


def test_tool_runtime_fields_are_hidden():
    model = ScriptedModel()
    build_agent(InMemorySaver(), model)
    for tool in model.tools.values():
        fields = tool.tool_call_schema.model_json_schema().get("properties", {})
        assert {"runtime", "user_id", "operation_id"}.isdisjoint(fields)


def test_model_call_loop_is_bounded():
    model = ScriptedModel(
        *[
            AIMessage(content="", tool_calls=[tool_call("missing_tool", str(i))])
            for i in range(MAX_MODEL_CALLS)
        ]
    )
    result = request(build_agent(InMemorySaver(), model), "Keep calling tools")
    assert len(model.inputs) == MAX_MODEL_CALLS
    assert "couldn't finish" in result["messages"][-1].text


@pytest.mark.parametrize("decision", ["approve", "reject"])
def test_interrupt_requires_explicit_decision(monkeypatch, decision):
    class CatalogLookup:
        def invoke(self, args):
            return {"id": args["book_id"], "name": "Dune", "author": "Frank Herbert"}

    operations = []
    monkeypatch.setattr(graph_module, "get_book_by_id", CatalogLookup())
    monkeypatch.setattr(
        "app.service.tool_service.apply_loan_action",
        lambda user_id, book_id, action, operation_id: (
            operations.append((user_id, book_id, action, operation_id))
            or {"success": True, "message": "Borrowed: Dune"}
        ),
    )
    saver = InMemorySaver()
    model = ScriptedModel(AIMessage(content="", tool_calls=[tool_call("borrow_book", book_id=7)]))
    graph = build_agent(saver, model)
    config = {"configurable": {"thread_id": "test"}, "recursion_limit": 40}
    request(graph, "Borrow Dune")
    (pending,) = graph.get_state(config).interrupts
    assert pending.value["book_name"] == "Dune"
    assert operations == []

    graph = build_agent(saver, ScriptedModel())
    result = graph.invoke(Command(resume={pending.id: decision}), config, context=UserContext(5))
    if decision == "approve":
        assert result["loan_result"]["success"]
        assert operations[0][:3] == (5, 7, "borrow")
    else:
        assert not operations
        assert result["messages"][-1].text == "Loan operation rejected."


def test_model_reasoning_is_excluded_from_checkpoint_messages():
    model = ScriptedModel(
        AIMessage(
            content="private trace</think>\nAvailable books",
            additional_kwargs={"reasoning_content": "another private trace"},
        )
    )
    result = request(build_agent(InMemorySaver(), model), "List books")
    assert result["messages"][-1].text == "Available books"
    assert "reasoning_content" not in result["messages"][-1].additional_kwargs

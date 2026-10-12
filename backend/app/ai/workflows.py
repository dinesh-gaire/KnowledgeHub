import logging

from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool
from langgraph.graph import END, START, MessagesState, StateGraph
from pydantic import ValidationError

from app.core.config import settings
from app.core.exceptions import AppError
from app.services.llm_service import invoke

logger = logging.getLogger(__name__)


class AgentState(MessagesState):
    tool_log: list[dict]  # every tool call made so far


def run_tool(tools: dict[str, BaseTool], name: str, arguments: dict):
    """Run one tool. Errors are returned as text so the model can recover."""
    if name not in tools:
        return f"Unknown tool: {name}", False
    try:
        return tools[name].invoke(arguments), True
    except ValidationError:
        return "Invalid arguments for this tool", False
    except AppError as exc:
        return exc.message, False
    except Exception:
        logger.exception("Tool %s failed", name)
        return "The tool failed", False


def build_agent(llm, tools: list[BaseTool]):
    """A small loop: the model picks tools, we run them, until it answers."""
    tools_by_name = {tool.name: tool for tool in tools}
    llm_with_tools = llm.bind_tools(tools)
    llm_must_answer = llm.bind_tools(tools, tool_choice="none")

    def call_model(state: AgentState):
        limit_reached = len(state["tool_log"]) >= settings.agent_max_tool_calls
        model = llm_must_answer if limit_reached else llm_with_tools
        return {"messages": [invoke(model, state["messages"])]}

    def call_tools(state: AgentState):
        log = list(state["tool_log"])
        replies = []
        for call in state["messages"][-1].tool_calls:
            if len(log) >= settings.agent_max_tool_calls:
                output, succeeded = "Tool limit reached. Answer now.", False
            else:
                output, succeeded = run_tool(tools_by_name, call["name"], call["args"])
                log.append(
                    {
                        "tool": call["name"],
                        "arguments": call["args"],
                        "succeeded": succeeded,
                    }
                )
            replies.append(
                ToolMessage(content=output, tool_call_id=call["id"], name=call["name"])
            )
        return {"messages": replies, "tool_log": log}

    def next_step(state: AgentState):
        return "tools" if state["messages"][-1].tool_calls else END

    graph = StateGraph(AgentState)
    graph.add_node("model", call_model)
    graph.add_node("tools", call_tools)
    graph.add_edge(START, "model")
    graph.add_conditional_edges("model", next_step, ["tools", END])
    graph.add_edge("tools", "model")
    return graph.compile()
"""LangGraph agent that powers the conversational side of the Log Interaction screen.

Graph shape:

    START -> agent -> (tool calls?) -> tools -> agent -> ... -> END

The `agent` node is the Groq LLM (gemma2-9b-it) with the five CRM tools bound.
When the LLM decides a tool is needed, LangGraph routes to the `tools` node
(a prebuilt ToolNode), executes it, feeds the result back to the LLM, and the
loop continues until the LLM produces a plain-text answer for the rep.
Conversation memory is kept per session via a checkpointer (thread_id).
"""
from datetime import date

from langchain_core.messages import AIMessage, SystemMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from .llm import get_llm
from .tools import TOOLS

SYSTEM_PROMPT = """You are an AI assistant embedded in a pharma CRM's "Log Interaction" \
screen, helping field sales reps log and manage their interactions with \
Healthcare Professionals (HCPs). Today's date is {today}.

You have tools to: log a new interaction, edit a logged interaction, search HCP \
profiles, fetch interaction history, and schedule follow-ups.

Guidelines:
- When the rep describes a meeting/call/visit (e.g. "Met Dr. Smith, discussed \
Product X, positive sentiment, shared brochures"), call `log_interaction` with \
their full message as the summary.
- When they ask to change/correct something already logged, call `edit_interaction`.
- Only call a tool when the rep's message actually contains the needed details. \
If they send something vague like "describe interaction", "log", or "help", do \
NOT call any tool — reply in plain text asking for the details (which HCP they \
met, what was discussed, the sentiment, any materials shared).
- After logging, confirm success, mention the key extracted details (HCP name, \
sentiment, materials), and offer ONE helpful next step such as scheduling a follow-up.
- Keep replies short, professional and friendly. Never invent data you did not \
extract or retrieve from tools.
- If the rep's message is unrelated to CRM work, politely steer them back."""


def build_graph():
    # Attempt chain: primary model -> fallback model (temp 0) -> fallback with a
    # little temperature. Groq occasionally rejects a generation with
    # `tool_use_failed` (malformed tool-call syntax); a retry with different
    # sampling almost always recovers.
    attempts = [
        lambda: get_llm().bind_tools(TOOLS),
        lambda: get_llm(fallback=True).bind_tools(TOOLS),
        lambda: get_llm(temperature=0.4, fallback=True).bind_tools(TOOLS),
    ]

    def agent_node(state: MessagesState):
        messages = [
            SystemMessage(content=SYSTEM_PROMPT.format(today=date.today().isoformat())),
            *state["messages"],
        ]
        last_error = None
        for make_llm in attempts:
            try:
                return {"messages": [make_llm().invoke(messages)]}
            except Exception as exc:
                last_error = exc
        # Every model attempt failed — answer gracefully instead of a 5xx so the
        # rep just sees a polite ask-again message in the chat.
        return {"messages": [AIMessage(content=(
            "Sorry, I couldn't process that. Could you describe the interaction "
            "with a few details — which HCP you met, what was discussed, the "
            f"sentiment, and any materials shared? (technical detail: {last_error})"
        ))]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(TOOLS))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")
    return graph.compile(checkpointer=MemorySaver())


_agent_graph = None


def get_agent_graph():
    """Build the graph lazily so the API can start (and the structured-form
    path can work) even before a GROQ_API_KEY is configured."""
    global _agent_graph
    if _agent_graph is None:
        _agent_graph = build_graph()
    return _agent_graph

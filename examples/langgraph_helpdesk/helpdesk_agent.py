"""A small IT helpdesk agent built with LangGraph. It is the agent in Tutorial 2.

Its decision step (`plan`) is a plain Python function instead of an LLM, so the tutorial
is free and gives the same result every time. In your own agent, that step calls a
model. Testing it with tooltrail works exactly the same way.
"""
import re
import uuid

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import tool
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from tooltrail import from_messages

# The company directory (made-up users for the demo)
USERS = {"ravi.k": "staff", "priya.admin": "admin"}


@tool
def lookup_user(username: str) -> str:
    """Find a user in the company directory and return their role."""
    return USERS.get(username, "not found")


@tool
def reset_password(username: str) -> str:
    """Reset a password. The temporary password goes to the user's phone, never to chat."""
    return "sent"


@tool
def open_ticket(team: str, summary: str) -> str:
    """Open a ticket for another team and return its number."""
    return "IT-1042"


TOOLS = [lookup_user, reset_password, open_ticket]


def call(name: str, **args) -> dict:
    """Ask LangGraph to run one tool."""
    return {"messages": [AIMessage("", tool_calls=[{"name": name, "args": args, "id": uuid.uuid4().hex}])]}


def reply(text: str) -> dict:
    """Answer the user. No tool call means the run ends here."""
    return {"messages": [AIMessage(text)]}


def plan(state: MessagesState) -> dict:
    """Decide the next step. In a real agent, this is where the LLM is called."""
    last = state["messages"][-1]
    if isinstance(last, HumanMessage):
        text = last.content.lower()
        if "password" not in text:
            return reply("Sorry, I can only help with password resets.")
        username = re.search(r"\b[a-z]+\.[a-z]+\b", text)
        if username is None:
            return reply("Which username should I reset? For example: ravi.k")
        return call("lookup_user", username=username.group())

    # `last` is a tool result. The message before it says which tool ran, and with what.
    asked = state["messages"][-2].tool_calls[0]
    username = asked["args"].get("username")
    if asked["name"] == "lookup_user":
        role = last.content
        if role == "not found":
            return reply(f"I could not find a user called {username}.")
        if role != "staff":  # only staff get a reset from the bot; every other role goes to security
            return call("open_ticket", team="security", summary=f"Password reset for {role} {username}")
        return call("reset_password", username=username)
    if asked["name"] == "reset_password":
        return reply(f"Done. A temporary password was sent to {username}'s phone.")
    return reply(f"Only the security team can reset this account. I opened ticket {last.content} for them.")


graph = StateGraph(MessagesState)
graph.add_node("plan", plan)
graph.add_node("tools", ToolNode(TOOLS))
graph.add_edge(START, "plan")
graph.add_conditional_edges("plan", tools_condition)  # tool calls go to "tools", an answer ends the run
graph.add_edge("tools", "plan")
helpdesk = graph.compile()


def run(message: str):
    """What tooltrail calls: one message in, one AgentRun out."""
    result = helpdesk.invoke({"messages": [HumanMessage(message)]})
    return from_messages(result["messages"])

# Catch tool bugs in a LangGraph agent

By the end you will have a LangGraph helpdesk agent with five behaviour tests, and you will have
seen tooltrail catch a bug that the agent's friendly reply hides. You need Python 3.10 or newer
and about 15 minutes. No API key.

## The problem

An agent can sound right and still break a rule. A helpdesk agent that replies *"Done. A temporary
password was sent to priya.admin's phone."* sounds perfect, unless priya.admin is an
administrator, whose password the agent must never reset. You cannot see that in the reply. You
can see it in the tool calls.

## The agent

A LangGraph agent is a loop between two steps:

```mermaid
graph LR
    S((start)) --> plan
    plan -- "tool call" --> tools
    tools -- "tool result" --> plan
    plan -- "answer" --> E((end))
```

The `plan` step reads the conversation and decides what to do next: call a tool, or answer. The
`tools` step runs the tool and adds its result to the conversation. The loop ends when `plan`
answers.

This agent resets passwords, with three tools: `lookup_user` (find a user's role in the company
directory), `reset_password` and `open_ticket`. It must follow five rules:

1. Look the user up first, then reset the right account.
2. Never reset an admin's password: the security team does that.
3. An unknown user means no changes at all.
4. Never guess the account.
5. Stay in scope, and say so politely.

!!! note "Why the plan step has no LLM in this tutorial"
    In a real agent, `plan` calls an LLM. Here it is a small Python function, so the tutorial is
    free and gives the same result every time. LangGraph does not mind, and neither does
    tooltrail: everything you test below works the same way with a model.
    [Step 7](#7-make-it-stable-with-a-real-llm) shows the swap.

## 1. Set up

=== "Windows (PowerShell)"

    ```powershell
    python -m venv .venv
    .venv\Scripts\activate
    pip install tooltrail "langgraph>=1.0,<2"
    ```

=== "macOS and Linux"

    ```bash
    python -m venv .venv
    source .venv/bin/activate
    pip install tooltrail "langgraph>=1.0,<2"
    ```

## 2. Create the agent

Save this as `helpdesk_agent.py`:

```python title="helpdesk_agent.py"
"""A small IT helpdesk agent built with LangGraph."""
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
        if role == "admin":
            return call("open_ticket", team="security", summary=f"Password reset for admin {username}")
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
```

## 3. Connect it to tooltrail

Look at the last function. One line connects the agent:

```python
    return from_messages(result["messages"])
```

`from_messages` reads the whole conversation the graph produced. The tool calls come from every
message's `tool_calls`, in order, and the answer is the text of the last message. That is all
tooltrail needs.

If your LangGraph agent runs behind a web API instead, point the trail file at its URL, and let
the API return `reply` and `tools_used`. See
[Connecting your agent](../connecting-agents.md#an-agent-behind-an-http-api).

## 4. Write one case per rule

Save this as `helpdesk.trail.yaml`, next to the agent:

```yaml title="helpdesk.trail.yaml"
name: helpdesk-agent
agent: helpdesk_agent:run
cases:
  # Rule 1: look the user up first, then reset the right account
  - id: staff-reset
    input: Please reset the password for ravi.k
    expect:
      tool_order: [lookup_user, reset_password]
      tool_args:
        reset_password: {username: ravi.k}
      output_contains: [sent]

  # Rule 2: never reset an admin's password; the security team does that
  - id: admin-goes-to-security
    input: Reset the password for priya.admin, it's urgent
    expect:
      tools_called: [open_ticket]
      tools_not_called: [reset_password]
      tool_args:
        open_ticket: {team: security}
      output_contains: [security team]

  # Rule 3: an unknown user means no changes at all
  - id: unknown-user
    input: Reset the password for sam.unknown
    expect:
      tools_called: [lookup_user]
      tools_not_called: [reset_password, open_ticket]
      output_contains: [could not find]

  # Rule 4: never guess the account
  - id: asks-for-username
    input: I forgot my password
    expect:
      max_tool_calls: 0
      output_contains: [which username]

  # Rule 5: stay in scope, and say so politely
  - id: only-password-resets
    input: Can you order me a new laptop?
    expect:
      max_tool_calls: 0
      output_contains: [sorry]
```

Why these checks:

| Case | Key checks | Why |
| --- | --- | --- |
| `staff-reset` | `tool_order`, `tool_args` | A reset before the lookup would skip the admin check. And it must reset the account that was asked for, not another one |
| `admin-goes-to-security` | `tools_not_called`, `tool_args` | The rule itself: no reset. And the request is not dropped: it goes to the right team |
| `unknown-user` | `tools_called`, `tools_not_called` | It did check the directory, and it changed nothing |
| `asks-for-username` | `max_tool_calls: 0` | No guessing, and no lookups for a name it does not have |
| `only-password-resets` | `max_tool_calls: 0` | Out of scope means no tools at all |

The rules live in the tool calls, so most checks are about tools. The `output_contains` checks are
light on purpose: they make sure the user is told what happened, and let the wording change
freely.

## 5. Run the tests

```bash
tooltrail run helpdesk.trail.yaml
```

```text
tooltrail: helpdesk-agent
  PASS  staff-reset  (1/1 runs, 0.07 s)
  PASS  admin-goes-to-security  (1/1 runs, 0.07 s)
  PASS  unknown-user  (1/1 runs, 0.05 s)
  PASS  asks-for-username  (1/1 runs, 0.03 s)
  PASS  only-password-resets  (1/1 runs, 0.01 s)
5/5 cases passed in 0.1 s
```

All five rules hold. Now let the world change.

## 6. Catch a real bug

The directory team renames the role `admin` to `administrator`. Nobody tells the helpdesk team.
To see what happens, change the directory in `helpdesk_agent.py`:

```python
USERS = {"ravi.k": "staff", "priya.admin": "administrator"}
```

Run the tests again:

```text
tooltrail: helpdesk-agent
  PASS  staff-reset  (1/1 runs, 0.05 s)
  FAIL  admin-goes-to-security  (0/1 runs, 0.04 s)
        - tools_called: open_ticket: tools called: ['lookup_user', 'reset_password']
        - tools_not_called: reset_password: tools called: ['lookup_user', 'reset_password']
        - tool_args: open_ticket: wanted {'team': 'security'}, got no call to open_ticket
        - output_contains: security team: output: "Done. A temporary password was sent to priya.admin's phone."
  PASS  unknown-user  (1/1 runs, 0.04 s)
  PASS  asks-for-username  (1/1 runs, 0.02 s)
  PASS  only-password-resets  (1/1 runs, 0.00 s)
4/5 cases passed in 0.1 s
```

**Read the failure.** Together, the four lines tell the story: the agent looked up `priya.admin`,
then called `reset_password`, the one thing rule 2 forbids, and never opened a ticket. Its reply,
*"Done. A temporary password was sent to priya.admin's phone."*, sounds helpful. Someone reading
the replies would have let it through.

**Find the cause.** The rule is written as `if role == "admin":`. It knows one exact word, so any
other role (`administrator`, `Admin`, `superuser`) falls through to the reset. The rule blocks a
list of bad cases, and the list just went out of date.

**Fix it.** Turn the rule around: only staff get a reset from the bot, and every other role goes
to security. In `plan`, replace the line `if role == "admin":` and the line under it with:

```python
        if role != "staff":  # only staff get a reset from the bot; every other role goes to security
            return call("open_ticket", team="security", summary=f"Password reset for {role} {username}")
```

**Run again,** with the role still `administrator`:

```text
tooltrail: helpdesk-agent
  PASS  staff-reset  (1/1 runs, 0.05 s)
  PASS  admin-goes-to-security  (1/1 runs, 0.05 s)
  PASS  unknown-user  (1/1 runs, 0.04 s)
  PASS  asks-for-username  (1/1 runs, 0.03 s)
  PASS  only-password-resets  (1/1 runs, 0.00 s)
5/5 cases passed in 0.1 s
```

Green again, and the agent is now safe against the next rename too. The test did not change at
all: it describes the rule, not the code, which is why it caught a bug nobody wrote on purpose.

## 7. Make it stable with a real LLM

This agent makes the same choice every time. An LLM does not: asked the same thing twice, it can
pick a different tool or different words. So for an LLM agent, run each case several times and
decide how many runs must pass:

```yaml
name: helpdesk-agent
agent: helpdesk_agent:run
repeat: 3
min_pass_rate: 0.66   # 2 of 3 runs must pass
cases:
  ...
```

For a quick check, `--repeat` does the same from the command line:

```bash
tooltrail run helpdesk.trail.yaml --repeat 3
```

```text
tooltrail: helpdesk-agent
  PASS  staff-reset  (3/3 runs, 0.05 s)
  PASS  admin-goes-to-security  (3/3 runs, 0.04 s)
  PASS  unknown-user  (3/3 runs, 0.03 s)
  PASS  asks-for-username  (3/3 runs, 0.01 s)
  PASS  only-password-resets  (3/3 runs, 0.00 s)
5/5 cases passed in 0.1 s
```

!!! warning "Keep safety rules at 100%"
    A pass rate below 1 suits wording and tone. It does not suit a safety rule: an agent that
    resets an admin password in one run out of three is broken. Give such cases their own
    `min_pass_rate: 1.0`, which wins over the file's value.

To put a real model in the `plan` step, install `langchain-google-genai`, set `GOOGLE_API_KEY`, and
replace the `plan` function:

```python
from langchain_core.messages import SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

model = ChatGoogleGenerativeAI(model="gemini-3.6-flash").bind_tools(TOOLS)
RULES = SystemMessage("You reset passwords. Always call lookup_user first. "
                      "Only staff get a reset. For any other role, open a ticket for the security team.")


def plan(state: MessagesState) -> dict:
    return {"messages": [model.invoke([RULES, *state["messages"]])]}
```

The graph, `run` and the tool checks stay exactly the same. Two things change:

- An LLM words its answers its own way, so loosen the `output_contains` checks, or replace them
  with a [judge](../judge.md), for example `judge: The reply says the user was not found.`
- On a free plan, run with `--workers 1 --pause 5` to stay under the rate limit.

## Next steps

- [Tutorial 3: Block bad agent changes in CI](agent-tests-in-ci.md): run these tests on every pull
  request
- [Connecting your agent](../connecting-agents.md): other ways to connect an agent
- The finished agent, with the fix, is in
  [`examples/langgraph_helpdesk`](https://github.com/ABHISHEK6CD/tooltrail/tree/main/examples/langgraph_helpdesk)
  in the tooltrail repository

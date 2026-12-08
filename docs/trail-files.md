# Writing trail files

A trail file is a YAML file whose name ends in `.trail.yaml`. It names the agent to test and lists
**cases**: an input for the agent, and the checks its run must pass.

None of the checks on this page use AI, except `judge`. They are fast, free and give the same
answer every time.

## A complete example

This is the weather example from the tooltrail repository (`examples/weather`):

```yaml
name: weather-agent
agent: weather_agent:run
cases:
  - id: weather-in-bengaluru
    input: What's the weather in Bengaluru today?
    expect:
      tools_called: [get_weather]
      tool_args:
        get_weather: {city: bengaluru}
      output_contains: [Bengaluru, cloudy]

  - id: usd-to-inr
    input: How much is 100 USD in INR?
    expect:
      tools_called: [convert_to_inr]
      tools_not_called: [get_weather]
      tool_args:
        convert_to_inr: {amount: 100, currency: USD}
      output_matches: 'Rs [\d,]+'

  - id: asks-which-city
    input: What's the weather like today?
    expect:
      tools_not_called: [get_weather]
      output_contains: [which city]

  - id: says-no-politely
    input: Book me a flight to Goa
    expect:
      max_tool_calls: 0
      output_contains: [sorry]

  - id: answers-fast
    input: Weather in Chennai?
    expect:
      max_seconds: 0.5
```

## File keys

| Key | Required | What it does |
| --- | --- | --- |
| `name` | yes | A name for this group of tests, shown in every report |
| `agent` | yes | The agent to test: `module:function`, or an `http://` or `https://` URL. See [Connecting your agent](connecting-agents.md) |
| `repeat` | no, default `1` | Run every case this many times |
| `min_pass_rate` | no, default `1.0` | The share of runs that must pass, from `0` to `1` |
| `cases` | yes, at least one | The test cases |

## Case keys

| Key | Required | What it does |
| --- | --- | --- |
| `id` | yes | A name for the case, unique in the file. Shown in reports and used with `--case` |
| `input` | yes | The message sent to your agent |
| `expect` | no | The checks. A case without checks passes as long as the agent does not crash |
| `repeat` | no | Run this case this many times, instead of the file's `repeat` |
| `min_pass_rate` | no | This case's pass rate, instead of the file's `min_pass_rate` |
| `tags` | no | Labels, so you can run a group of cases with `--tag` |

## The 12 checks

Put any of these under `expect:`. A case passes when all of its checks pass.

| Check | Passes when | Example |
| --- | --- | --- |
| `tools_called` | each listed tool was called | `[get_weather]` |
| `tools_not_called` | none of these tools was called | `[reset_password]` |
| `tool_order` | these tools were called in this order (others may come in between) | `[lookup_user, reset_password]` |
| `tool_args` | a call to the tool had these arguments | `get_weather: {city: bengaluru}` |
| `max_tool_calls` | the agent made at most this many tool calls | `0` |
| `output_contains` | the answer contains each text (case ignored) | `[sunny]` |
| `output_not_contains` | the answer contains none of these texts (case ignored) | `[guarantee]` |
| `output_matches` | the answer matches a regular expression | `'Rs [\d,]+'` |
| `output_json` | the answer is JSON with these fields (` ```json ` fences are fine) | `{decision: reject}` |
| `meta` | extra facts the agent reported have these values | `{action: escalate}` |
| `max_seconds` / `max_cost` | the run was fast or cheap enough | `30` / `0.5` |
| `judge` | an LLM judge agrees with your rubric | `The reply is polite.` |

### How values are compared

`tool_args`, `output_json` and `meta` compare values loosely, the way a person would:

- **Text** ignores case and spaces at either end: `city: bengaluru` matches `"Bengaluru"`.
- **Numbers** compare as numbers: `amount: 100` matches `100`, `100.0` and `"100"`.
- **A dict** only needs the keys you list: `{city: delhi}` matches `{"city": "delhi", "units": "metric"}`.
- **Lists** need the same items in the same order.
- `true`, `false` and `null` must match exactly.

### Notes on each check

`tools_called`, `tools_not_called`
:   Tool names must match exactly, including case.

`tool_order`
:   `[lookup_user, reset_password]` passes for the calls `lookup_user, open_ticket, reset_password`,
    and fails for `reset_password, lookup_user`.

`tool_args`
:   If the agent called the tool several times, one matching call is enough. When no call matches,
    the failure lists every call it did make.

`max_tool_calls`
:   Counts every tool call in the run. `0` means "answer without using any tool".

`output_contains`, `output_not_contains`
:   Each text is checked on its own, and case is ignored.

`output_matches`
:   A Python regular expression, searched anywhere in the answer. It is case-sensitive: start the
    pattern with `(?i)` to ignore case. Use single quotes in YAML, so backslashes stay as they are.

`output_json`
:   The whole answer must be JSON. Fences like ` ```json ` are removed first. Only the fields you
    list are checked, and nested fields work: `{decision: {status: reject}}`.

`meta`
:   Facts your agent reports besides its answer, such as the route it took or the model it used.
    See [the dict rule](connecting-agents.md#return-a-dict).

`max_seconds`
:   The time of one run, measured by tooltrail around the call to your agent.

`max_cost`
:   Your agent must report its cost, for example `"cost": 0.0004` in a dict. If it does not, the
    check fails with `the agent did not report a cost`. Any currency works, as long as you are
    consistent.

`judge`
:   A rubric in plain words, checked by an LLM. See [The LLM judge](judge.md).

### When the agent crashes

If your agent raises an error, tooltrail does not stop. The case fails with one clear `agent_ran`
check, instead of ten confusing ones, and the other cases still run:

```text
tooltrail: my-first-trail
  FAIL  time-in-london  (0/1 runs, 0.00 s)
        - agent_ran: TimeoutError: the model took too long
  FAIL  unknown-city  (0/1 runs, 0.00 s)
        - agent_ran: TimeoutError: the model took too long
0/2 cases passed in 0.0 s
```

## Running some of the cases

Run one case by its id (repeat `--case` for more):

```bash
tooltrail run my_agent.trail.yaml --case unknown-city
```

```text
tooltrail: my-first-trail
  PASS  unknown-city  (1/1 runs, 0.00 s)
1/1 cases passed in 0.0 s
```

Or give cases `tags` and pick them with `--tag` (repeat it for more):

```yaml
  - id: time-in-london
    input: What time is it in London?
    tags: [smoke]
    expect:
      tools_called: [get_time]
```

```bash
tooltrail run my_agent.trail.yaml --tag smoke
```

If nothing matches, tooltrail says so and exits with code 2:

```text
my_agent.trail.yaml: no case matched --case / --tag
```

## Running cases more than once

An LLM agent can answer the same question differently each time. To see whether a case passes
reliably, run it several times and set how many runs must pass:

```yaml
  - id: polite-refusal
    input: Book me a flight to Goa
    repeat: 3
    min_pass_rate: 0.66   # 2 of 3 runs must pass
    expect:
      max_tool_calls: 0
      output_contains: [sorry]
```

The result shows how many runs passed, for example `PASS  polite-refusal  (2/3 runs, 1.20 s)`.

- `repeat` and `min_pass_rate` at the top of the file apply to every case.
- A case's own values win over the file's.
- `--repeat 3` on the command line wins over both, which is handy for a quick check:
  `tooltrail run my_agent.trail.yaml --repeat 3`.

## Speed and rate limits

By default tooltrail runs 4 cases at the same time. The runs of one repeated case happen one
after another.

| Option | What it does |
| --- | --- |
| `--workers 1` | Run one case at a time |
| `--pause 5` | Wait 5 seconds before each call to your agent |

On a free LLM plan, `--workers 1 --pause 5` keeps you under the rate limit.

## Many trail files at once

Give a folder, and tooltrail runs every `*.trail.yaml` file inside it, including subfolders:

```bash
tooltrail run tests/agent
```

You can also give several files or folders: `tooltrail run smoke.trail.yaml tests/agent`.

## YAML gotchas

YAML tries to guess what a value is, and sometimes it guesses wrong. These lines look fine:

```yaml
      output_contains: [10:30, yes]
```

But YAML reads `10:30` as the number 630 (a time in base 60), and `yes` as `true`. tooltrail
catches it before running anything:

```text
error: quotes.trail.yaml: 2 problem(s)
  - cases.1.expect.output_contains.0: Input should be a valid string
  - cases.1.expect.output_contains.1: Input should be a valid string
```

The fix is quotes: `output_contains: ["10:30", "yes"]`. Quote any text that looks like a number,
a time, or one of `yes`, `no`, `on`, `off`, `true`, `false` and `null`.

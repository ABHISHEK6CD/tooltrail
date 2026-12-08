# Changelog

All notable changes to tooltrail are listed here. Versions follow
[Semantic Versioning](https://semver.org/): a bug fix raises the last number (0.1.0 to 0.1.1), a
new feature raises the middle one (0.1.1 to 0.2.0).

## 0.1.0

The first release.

### Added

- Trail files: tests for AI agents in simple YAML, with 12 checks for tool calls, answers, facts,
  time and cost. Typos in a trail file are reported with their exact place.
- Adapters for Python functions (sync and async), agents behind an HTTP API, and LangChain and
  LangGraph messages, plus `Recorder` for agents whose tools are plain Python functions.
- An optional Gemini LLM judge with cached verdicts, and `--judge` to bring your own.
- The `tooltrail` command: `init` for a working example, and `run` with console, JUnit XML,
  Markdown and JSON reports, and a results table on the GitHub Actions summary page.
- A pytest plugin that runs every case of a trail file as a test, and `expect(...)` for tests
  written in Python.

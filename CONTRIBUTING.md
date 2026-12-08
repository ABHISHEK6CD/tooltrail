# Contributing to tooltrail

Thank you for helping! Small fixes to docs and examples are as welcome as code.

## Set up

```bash
git clone https://github.com/ABHISHEK6CD/tooltrail.git
cd tooltrail
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest -q
```

All tests should pass. Then try the examples, the way CI runs them:

```bash
tooltrail run examples/weather
pytest examples/weather -q
pip install -r examples/langgraph_helpdesk/requirements.txt
tooltrail run examples/langgraph_helpdesk
```

To work on the docs, preview them with live reload at http://localhost:8000:

```bash
pip install zensical
zensical serve
```

## Making a change

1. Open an issue first for anything bigger than a small fix, so we can agree on the idea.
2. Add or update a test for your change.
3. Keep the README and docs in step with the code. Every command in the docs must work when
   copied, and every page shows the output it gives.
4. Open a pull request with a short description of what changed and why.

## Good first issues

Look for the `good first issue` label. Ask questions in the issue: there are no silly questions.

import sys

import pytest

from tooltrail.cli import main


@pytest.fixture(autouse=True)
def clean(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "path", sys.path[:])
    monkeypatch.delitem(sys.modules, "my_agent", raising=False)
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)


def test_init_then_run_passes(tmp_path, monkeypatch, capsys):
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    assert main(["init"]) == 0
    assert main(["run", "my_agent.trail.yaml", "--junit", "r.xml", "--markdown", "r.md", "--json", "r.json"]) == 0
    assert 'failures="0"' in (tmp_path / "r.xml").read_text(encoding="utf-8")
    assert "2/2 cases passed" in capsys.readouterr().out
    assert "| time-in-london | pass |" in summary.read_text(encoding="utf-8")


def test_failures_exit_1_and_broken_files_exit_2(tmp_path):
    main(["init"])
    text = (tmp_path / "my_agent.trail.yaml").read_text(encoding="utf-8")
    (tmp_path / "wrong.trail.yaml").write_text(text.replace('"09:30"', '"10:30"'), encoding="utf-8")
    assert main(["run", "wrong.trail.yaml"]) == 1
    (tmp_path / "typo.trail.yaml").write_text(text.replace("tools_called", "tool_caled"), encoding="utf-8")
    assert main(["run", "typo.trail.yaml"]) == 2

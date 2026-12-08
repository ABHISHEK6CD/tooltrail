"""Read a YAML test file (a "trail file") and check that it is written correctly."""
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator


class SuiteError(Exception):
    """The YAML file has a mistake. The message says where."""


class Expect(BaseModel):
    model_config = ConfigDict(extra="forbid")  # a typo like "tool_caled" becomes a clear error

    tools_called: list[str] = []
    tools_not_called: list[str] = []
    tool_order: list[str] = []
    tool_args: dict[str, dict[str, Any]] = {}
    max_tool_calls: int | None = None
    output_contains: list[str] = []
    output_not_contains: list[str] = []
    output_matches: str | None = None
    output_json: dict[str, Any] | None = None
    meta: dict[str, Any] = {}
    max_seconds: float | None = None
    max_cost: float | None = None
    judge: str | None = None


class Case(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    input: str
    expect: Expect = Field(default_factory=Expect)
    repeat: int | None = Field(default=None, ge=1)
    min_pass_rate: float | None = Field(default=None, ge=0, le=1)
    tags: list[str] = []


class Suite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    agent: str
    repeat: int = Field(default=1, ge=1)
    min_pass_rate: float = Field(default=1.0, ge=0, le=1)
    cases: list[Case] = Field(min_length=1)

    @model_validator(mode="after")
    def ids_are_unique(self):
        ids = [case.id for case in self.cases]
        repeated = sorted({i for i in ids if ids.count(i) > 1})
        if repeated:
            raise ValueError(f"case ids must be unique; repeated: {', '.join(repeated)}")
        return self


def load_suite(path: str | Path) -> Suite:
    path = Path(path)
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as e:
        raise SuiteError(f"{path}: cannot read the file: {e}") from e
    try:
        return Suite.model_validate(data)
    except ValidationError as e:
        lines = [f"{path}: {e.error_count()} problem(s)"]
        for error in e.errors():
            where = ".".join(str(part) for part in error["loc"]) or "file"
            lines.append(f"  - {where}: {error['msg']}")
        raise SuiteError("\n".join(lines)) from e

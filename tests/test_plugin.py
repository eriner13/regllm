"""Gate the repository-local Claude Code/Codex plugin against the actual CLI."""

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from regllm.cli import COMMANDS, _parser
from regllm.export import TARGETS
from regllm.sources.registry import SOURCES

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
SKILL_NAMES = {"regllm-build", "regllm-export", "regllm-eval"}
DOCTOR = ROOT / "commands" / "doctor.md"
URL = "https://github.com/esploro-group/regllm"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_markdown(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"{path}: missing YAML front matter"
    _, frontmatter, body = text.split("---\n", 2)
    fields = yaml.safe_load(frontmatter)
    assert isinstance(fields, dict), f"{path}: invalid front matter"
    assert isinstance(fields.get("description"), str) and fields["description"].strip(), path
    return fields, body


def cli_examples(body: str) -> list[list[str]]:
    """Read CLI invocations in fenced shell blocks and inline Markdown code."""
    snippets = re.findall(r"```[^\n]*\n(.*?)```|(?<!`)`([^`\n]+)`(?!`)", body, re.S)
    lines = [line for block, inline in snippets for line in (block or inline).splitlines()]
    return [
        shlex.split(line.strip()) for line in lines if re.match(r"^regllm(?:\s|$)", line.strip())
    ]


def check_cli_examples(body: str) -> list[list[str]]:
    commands = cli_examples(body)
    assert commands, "no CLI example found"
    parser = _parser()
    subparsers = next(
        action for action in parser._actions if isinstance(action, argparse._SubParsersAction)
    )
    assert set(subparsers.choices) == set(COMMANDS)
    for _, *args in commands:
        assert args, "bare regllm command"
        if args[0].startswith("-"):
            assert args in (["--help"], ["--version"]), f"unknown regllm invocation: {args}"
            continue
        command = args[0]
        assert command in COMMANDS, f"unknown regllm command: {command}"
        # Validate concrete flags, choices, and required arguments with the actual parser.
        # A misplaced option or renamed positional argument must fail this gate too.
        if "--help" in args:
            assert args == [command, "--help"], f"invalid help invocation: {args}"
        else:
            try:
                parsed = parser.parse_args(args)
            except SystemExit as exc:
                raise AssertionError(f"invalid CLI example: {args}") from exc
            if command == "export":
                assert parsed.to in TARGETS, f"noncanonical export target: {parsed.to}"
            if command in ("build", "fetch") and parsed.source:
                spec = SOURCES[parsed.source]
                if spec.position == "user-files" or not spec.network:
                    assert parsed.path and parsed.offline, (
                        f"source {parsed.source} must use supplied files and offline mode"
                    )
    return commands


def test_repository_plugin_manifests():
    plugin = read_json(ROOT / ".claude-plugin" / "plugin.json")
    market = read_json(ROOT / ".claude-plugin" / "marketplace.json")
    assert plugin["name"] == market["name"] == "regllm"
    assert plugin["homepage"] == plugin["repository"] == URL
    assert plugin["license"] == "MIT"
    assert plugin["description"].strip()
    assert market["owner"]["name"].strip()
    assert len(market["plugins"]) == 1
    entry = market["plugins"][0]
    assert entry["name"] == plugin["name"]
    assert entry["source"] == "./"
    assert entry["description"].strip()


def test_skill_inventory_and_frontmatter():
    assert {p.name for p in SKILLS.iterdir() if p.is_dir()} == SKILL_NAMES
    for name in SKILL_NAMES:
        fields, body = read_markdown(SKILLS / name / "SKILL.md")
        assert fields["name"] == name
        assert body.strip()
    _, body = read_markdown(DOCTOR)
    assert body.strip()


@pytest.mark.parametrize(
    "path", [*(SKILLS / name / "SKILL.md" for name in sorted(SKILL_NAMES)), DOCTOR]
)
def test_skill_cli_references(path: Path):
    _, body = read_markdown(path)
    commands = check_cli_examples(body)
    required = {
        "regllm-build": {"build", "validate", "stats"},
        "regllm-export": {"validate", "stats", "export"},
        "regllm-eval": {"eval"},
        "commands": {"build", "validate", "stats", "eval"},
    }
    assert required[path.parent.name] <= {args[1] for args in commands}


@pytest.mark.parametrize(
    "example",
    [
        "`regllm removed-command --help`",
        "`regllm eval --help --typo`",
        "`regllm export records --to removed-target -o out`",
        "`regllm export records --to azure-sft -o out`",
        "`regllm build --source fca -o out`",
        "`regllm fetch --source fca -o out`",
        "`regllm eval predictions --records records --typo`",
    ],
)
def test_cli_reference_gate_rejects_drift(example: str):
    with pytest.raises(AssertionError):
        check_cli_examples(example)


def test_source_and_export_safety_guidance():
    # These are instructions for the agent, not a new access-control mechanism.
    _, build = read_markdown(SKILLS / "regllm-build" / "SKILL.md")
    for position in ("ships", "fetch-for-user", "user-files"):
        assert f"`{position}`" in build
    assert "never fetch" in build
    assert "Unknown positions" in build
    assert "inside the firm" in build
    assert "Keep model enrichment off" in build
    _, export = read_markdown(SKILLS / "regllm-export" / "SKILL.md")
    assert "Do not execute" in export and "upload files" in export
    assert "start a training job" in " ".join(export.split())
    _, evaluation = read_markdown(SKILLS / "regllm-eval" / "SKILL.md")
    assert "a high score is not legal correctness" in evaluation


def test_readme_and_ci_plugin_entry_points():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for command in (
        "claude plugin marketplace add esploro-group/regllm",
        "claude plugin install regllm@regllm",
        "codex plugin marketplace add esploro-group/regllm",
        "codex plugin add regllm@regllm",
    ):
        assert command in readme
    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    steps = workflow["jobs"]["plugin"]["steps"]
    commands = "\n".join(step.get("run", "") for step in steps)
    assert "uv sync --locked" in commands
    assert "pytest tests/test_plugin.py" in commands
    assert "claude plugin validate ." in commands


def doctor_shell() -> str:
    _, body = read_markdown(DOCTOR)
    blocks = re.findall(r"```sh\n(.*?)```", body, re.S)
    assert len(blocks) == 1
    script = blocks[0]
    assert 'example_dir="${CLAUDE_PLUGIN_ROOT}/skills/regllm-build/example"' in script
    return script


def test_doctor_plugin_root_placeholder():
    # Claude Code substitutes this literal in Markdown; it does not export a Bash variable.
    assert doctor_shell().count("${CLAUDE_PLUGIN_ROOT}") == 1


@pytest.mark.skipif(shutil.which("sh") is None, reason="doctor example requires a POSIX shell")
def test_doctor_from_empty_directory(tmp_path: Path):
    """Execute the actual documented shell block with the harness's path substitution."""
    plugin_root = tmp_path / "installed plugin"
    example_dir = plugin_root / "skills" / "regllm-build" / "example"
    shutil.copytree(SKILLS / "regllm-build" / "example", example_dir)
    temp_root = tmp_path / "doctor outputs"
    cwd = tmp_path / "empty workspace"
    cwd.mkdir()
    temp_root.mkdir()
    cli = shutil.which("regllm")
    assert cli, "the regllm console entry point must be installed"
    subprocess.run([cli, "--help"], cwd=cwd, capture_output=True, check=True)

    # Simulate only the documented inline replacement, not an exported shell variable.
    env = {**os.environ, "TMPDIR": str(temp_root)}
    env.pop("CLAUDE_PLUGIN_ROOT", None)
    script = doctor_shell().replace("${CLAUDE_PLUGIN_ROOT}", str(plugin_root))
    result = subprocess.run(
        ["sh", "-c", script],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert not list(cwd.iterdir())
    assert "2/2 records passed" in result.stdout
    assert "Doctor outputs:" in result.stdout
    objects = [
        json.JSONDecoder().raw_decode(result.stdout[m.start() :])[0]
        for m in re.finditer(r"(?m)^\{", result.stdout)
    ]
    stats, report = objects
    assert stats["records"] == 2
    assert stats["by_position"] == {"ships": 2}
    assert report["scored"] == 2 and report["missing"] == 0
    assert report["overall"]["score"] == 0.5
    assert report["overall"]["verdict"] is None
    assert report["by_task"]["qa"] == report["overall"]
    assert len(list(temp_root.iterdir())) == 1

    # A missing installed example must fail before creating outputs or invoking the CLI.
    for script in (
        doctor_shell().replace("${CLAUDE_PLUGIN_ROOT}", str(tmp_path / "missing plugin")),
        doctor_shell(),
    ):
        failed = subprocess.run(
            ["sh", "-c", script], cwd=cwd, env=env, capture_output=True, text=True
        )
        assert failed.returncode != 0
        assert not failed.stdout
        assert len(list(temp_root.iterdir())) == 1

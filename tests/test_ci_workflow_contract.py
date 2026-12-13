#!/usr/bin/env python3

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "ci.yml"

EXPECTED_COMMANDS = [
    "python3 skills/implementation-loop/tests/test_workflow_toml_contract.py",
    "python3 skills/implementation-loop/tests/test_issue_creation_contract.py",
    "bash custom-instructions/tests/test-openai-routing-contract.sh",
    "python3 tests/test_ci_workflow_contract.py",
]
PLATFORM_SPECIFIC_COMMANDS = [
    "python3 hooks/tests/test_textlint_boundaries.py",
]


def fail(message: str) -> None:
    raise AssertionError(message)


def load_workflow() -> str:
    if not WORKFLOW.is_file():
        fail(f"missing workflow: {WORKFLOW.relative_to(ROOT)}")
    return WORKFLOW.read_text(encoding="utf-8")


def indentation(line: str) -> int:
    return len(line) - len(line.lstrip())


def nested_block(lines: list[str], key: str, parent_indent: int = -1) -> tuple[list[str], int]:
    target = f"{key}:"
    for index, line in enumerate(lines):
        if line.strip() != target:
            continue
        key_indent = indentation(line)
        if key_indent <= parent_indent:
            continue

        block: list[str] = []
        for child in lines[index + 1 :]:
            if not child.strip() or child.lstrip().startswith("#"):
                block.append(child)
                continue
            if indentation(child) <= key_indent:
                break
            block.append(child)
        return block, key_indent
    fail(f"missing YAML block: {key}")


def event_targets_main(on_block: list[str], event: str) -> bool:
    event_block, event_indent = nested_block(on_block, event)
    for index, line in enumerate(event_block):
        stripped = line.strip()
        if not stripped.startswith("branches:") or indentation(line) <= event_indent:
            continue
        value = stripped.removeprefix("branches:").strip()
        if value.startswith("[") and value.endswith("]"):
            branches = [item.strip().strip("'\"") for item in value[1:-1].split(",")]
            return "main" in branches
        branch_indent = indentation(line)
        branches = []
        for child in event_block[index + 1 :]:
            if not child.strip() or child.lstrip().startswith("#"):
                continue
            if indentation(child) <= branch_indent:
                break
            item = child.strip()
            if item.startswith("-"):
                branches.append(item[1:].strip().strip("'\""))
        return "main" in branches
    return False


def checkout_step(lines: list[str]) -> list[str]:
    for index, line in enumerate(lines):
        if not re.match(r"^\s*(?:-\s*)?uses:\s*actions/checkout@", line):
            continue
        step_indent = indentation(line)
        step = [line]
        for child in lines[index + 1 :]:
            if not child.strip() or child.lstrip().startswith("#"):
                step.append(child)
                continue
            if indentation(child) < step_indent:
                break
            if indentation(child) == step_indent and child.lstrip().startswith("-"):
                break
            step.append(child)
        return step
    fail("workflow must check out the repository")


def checkout_ref(step: list[str]) -> str:
    for line in step:
        match = re.match(r"^\s*ref:\s*(.+?)\s*$", line)
        if match:
            return match.group(1).strip().strip("'\"")
    fail("checkout must set an explicit ref")


def validate_run_commands(run_commands: list[str]) -> None:
    missing = [command for command in EXPECTED_COMMANDS if command not in run_commands]
    if missing:
        fail("missing workflow commands: " + ", ".join(missing))
    platform_specific = [command for command in PLATFORM_SPECIFIC_COMMANDS if command in run_commands]
    if platform_specific:
        fail("macOS-only check must not run in the Ubuntu job: " + ", ".join(platform_specific))


def main() -> int:
    text = load_workflow()
    lines = text.splitlines()

    on_block, on_indent = nested_block(lines, "on")
    if on_indent != 0:
        fail("on must be a top-level workflow key")
    for event in ("pull_request", "push"):
        if not event_targets_main(on_block, event):
            fail(f"{event} must target main")

    if not any(
        re.match(r"^\s*runs-on:\s*ubuntu-[A-Za-z0-9][A-Za-z0-9._-]*\s*$", line)
        for line in lines
    ):
        fail("workflow must use an Ubuntu runner")

    # HIR-299-CI-01: validate the PR integration commit, not only its head.
    expected_ref = "${{ github.sha }}"
    actual_ref = checkout_ref(checkout_step(lines))
    if actual_ref != expected_ref:
        fail(f"checkout ref must use the PR integration SHA for pull requests and github.sha for pushes; observed {actual_ref}")

    run_commands = [
        match.group(1).strip()
        for line in lines
        if (match := re.match(r"^\s*(?:-\s*)?run:\s*(.+?)\s*$", line))
    ]
    validate_run_commands(run_commands)

    lowered = text.lower()
    if "secrets." in lowered:
        fail("workflow must not depend on GitHub secrets")
    if "macos-latest" in lowered:
        fail("workflow must not use macos-latest")
    if any(re.match(r"^\s*matrix:\s*", line) for line in lines):
        fail("workflow must not define a matrix")

    print("[PASS] GitHub Actions workflow contract")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as error:
        print(f"[FAIL] {error}", file=sys.stderr)
        raise SystemExit(1)

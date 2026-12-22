#!/usr/bin/env python3
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "create-issue" / "SKILL.md"

assert SKILL.is_file(), "skills/create-issue/SKILL.md must exist"
text = SKILL.read_text(encoding="utf-8")
paragraphs = [paragraph for paragraph in text.split("\n\n") if paragraph.strip()]

assert any(
    re.search(r"リポジトリ.*(?:確認する前|確認前).*?(?:推測|未確認).*?Description", paragraph, re.DOTALL)
    for paragraph in paragraphs
)
assert "artifact_key: plan" in text
assert any(re.search(r"Plan.*未承認", paragraph, re.DOTALL) for paragraph in paragraphs)
assert any(
    re.search(r"(?:同じ|同一).*コメント.*(?:更新|再利用)", paragraph, re.DOTALL)
    for paragraph in paragraphs
)

print("[PASS] create-issue skill keeps Description concise and reuses one mutable Plan draft")


# HIR-330: Agent-created issues bootstrap a Subscription through the existing
# Assignee path, then return Assignee to the actual next actor.
for required in ("Assignee", "Subscription"):
    assert required in text, f"create-issue skill missing HIR-330 contract: {required}"
for actor_role in ("Human", "Agent"):
    assert actor_role in text, f"create-issue skill missing actor role: {actor_role}"
assert re.search(r"(?:一度だけ|繰り返さない|冪等)", text)
assert any(
    re.search(r"(?:本来|元).*(?:next actor|Assignee|担当).*(?:戻|復元)", paragraph, re.DOTALL)
    for paragraph in paragraphs
)

# HIR-331: the temporary Human assignment used only for Subscription
# bootstrap is an intermediate operation, not a durable stop signal.
assert any(
    re.search(
        r"一時.*(?:停止判定|停止条件).*(?:対象ではない|対象にしない|停止しない|とみなさない)",
        paragraph,
        re.DOTALL,
    )
    for paragraph in paragraphs
)
assert re.search(r"(?:next actor|次の担当|次に行動する担当)", text, re.IGNORECASE)

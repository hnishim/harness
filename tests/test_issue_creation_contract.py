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

# Check the published routing examples against the common destination setting.
instructions = (ROOT / "custom-instructions/openai-instructions.md").read_text(encoding="utf-8")
implementation = (ROOT / "skills/implementation/SKILL.md").read_text(encoding="utf-8")
for document in (instructions, text, implementation):
    for term in ("変更対象・目的・完了条件", "分割して相互参照", "管理先と識別子"):
        assert term in document, f"Missing routing rule: {term}"
for document in (instructions, text):
    for term in ("会話中の製品名や発見場所で決めず", "一意なら自律的に起票", "曖昧な場合だけ本人に確認"):
        assert term in document, f"Missing decision rule: {term}"

destinations = re.findall(r"Whereiam製品固有の新規起票先は \*\*(\w+)\*\*", instructions)
assert destinations == ["GitHub"], destinations
examples = re.findall(r"^\| ([^|]+) \| ([^|]+) \|$", text, re.MULTILINE)
for scenario, expected in (
    ("レビュー画面", "GitHub"),
    ("固有のCI", "GitHub"),
    ("Harnessの不具合", "Linear"),
    ("課題管理方法", "Linear"),
    ("共通開発基盤", "Linear"),
    ("独立して必要", "分割して相互参照"),
    ("調査後も不明", "本人に確認"),
):
    matches = [route for case, route in examples if scenario in case]
    assert len(matches) == 1, (scenario, matches)
    actual = destinations[0] if matches[0] == "製品の新規起票先" else matches[0]
    assert actual == expected, (scenario, actual, expected)
print("[PASS] seven issue routing examples agree with the configured destination")

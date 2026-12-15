"""Tests for the arms (harness/arms.py) and the ablation's image withholding (harness/trial.py).

uv run --with pytest pytest tests/test_arms.py
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# chatlas is in the harness's environment, not the agent's
types = pytest.importorskip("chatlas.types")

from harness import arms, trial

ContentImageInline, ContentText, ContentToolResult = (
    types.ContentImageInline,
    types.ContentText,
    types.ContentToolResult,
)


def test_norender_arms():
    for name, skill in [("baseline_norender", False), ("rich_norender", True)]:
        arm = arms.load(name)
        assert not arm.render
        assert "show_png" not in arm.system_prompt
        assert bool(arm.skill_dir) is skill


def test_norender_changes_the_hash_but_only_there():
    assert arms.load("baseline").render
    assert "show_png" in arms.load("baseline").system_prompt
    assert arms.load("baseline_norender").hash != arms.load("baseline").hash
    # The skill is the same files; the prompt and the render flag make the difference
    assert arms.load("rich_norender").skill_dir == arms.load("rich").skill_dir
    assert arms.load("rich_norender").hash != arms.load("rich").hash


def test_withhold_images():
    image = ContentImageInline(data="aGk=", image_content_type="image/png")
    res = ContentToolResult(value=[ContentText(text="ok"), image, image])
    assert trial.withhold_images(res) == 2
    assert [v.text for v in res.value] == ["ok", trial.WITHHELD, trial.WITHHELD]

    text_only = ContentToolResult(value="plain output")
    assert trial.withhold_images(text_only) == 0
    assert text_only.value == "plain output"

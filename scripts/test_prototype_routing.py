#!/usr/bin/env python3
"""Routing checks for prototype entry points and refinement scope.

These checks read the routing documents and assert that each request type has
a defined path, that the new refinement route and the older Hallmark and
business-fix routes do not contradict each other, and that both the direct
skill call and the SDLC stage route reach the same method document.

They check the routing text, not the behaviour of a live agent.
"""

from __future__ import annotations

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parent.parent
SKILL_PATH = ROOT / "skills" / "sdlc-prototype" / "SKILL.md"
INTEGRATION_PATH = (
    ROOT / "skills" / "sdlc" / "references" / "integrations" / "product-prototype.md"
)
REFINEMENT_PATH = ROOT / "skills" / "sdlc-prototype" / "references" / "unslop-refinement.md"
HALLMARK_PATH = ROOT / "skills" / "sdlc-prototype" / "references" / "hallmark-catalog.md"


def read(path: Path) -> str:
    """Return the document text with line wrapping collapsed to single spaces."""
    return re.sub(r"\s+", " ", path.read_text(encoding="utf-8"))


def contains(document: str, phrase: str) -> bool:
    """Match a phrase whether or not the document wraps it across lines."""
    if phrase in document:
        return True
    return re.sub(r"\s+", "", phrase) in re.sub(r"\s+", "", document)


class RoutingDocumentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.skill = read(SKILL_PATH)
        self.integration = read(INTEGRATION_PATH)
        self.refinement = read(REFINEMENT_PATH)
        self.hallmark = read(HALLMARK_PATH)

    def assertContains(self, document: str, phrase: str) -> None:
        self.assertTrue(contains(document, phrase), f"missing phrase: {phrase}")

    def assertContainsAll(self, document: str, phrases: tuple[str, ...]) -> None:
        for phrase in phrases:
            self.assertContains(document, phrase)

    def test_skill_recalls_the_refinement_route_by_natural_request(self) -> None:
        self.assertContainsAll(
            self.skill,
            ("优化已有项目的 UI", "哪里乱", "存量页面精修"),
        )

    def test_skill_points_to_the_refinement_reference_on_demand(self) -> None:
        self.assertContains(self.skill, "references/unslop-refinement.md")
        self.assertTrue(REFINEMENT_PATH.exists())

    def test_skill_has_a_working_method_section_for_the_refinement_route(self) -> None:
        self.assertContains(self.skill, "优化已有项目的 UI")
        self.assertContainsAll(
            self.skill,
            ("正常入口", "代表页", "隔离目录", "获准源码范围"),
        )

    def test_stage_route_reaches_the_same_method_document(self) -> None:
        self.assertContains(
            self.integration,
            "../../../sdlc-prototype/references/unslop-refinement.md",
        )
        relative = INTEGRATION_PATH.parent / "../../../sdlc-prototype/references/unslop-refinement.md"
        self.assertEqual(REFINEMENT_PATH, relative.resolve())

    def test_both_entry_points_name_the_same_method_document(self) -> None:
        self.assertContains(self.skill, "unslop-refinement.md")
        self.assertContains(self.integration, "unslop-refinement.md")
        self.assertContains(self.integration, "唯一方法说明")

    def test_four_request_types_have_a_defined_path(self) -> None:
        self.assertContainsAll(
            self.integration,
            (
                "看看这个页面哪里乱",
                "优化这个已有项目的 UI",
                "单独做一版给我看",
                "直接改好这个页面",
            ),
        )

    def test_ordinary_business_fix_does_not_trigger_refinement(self) -> None:
        self.assertContains(self.integration, "普通业务修复不触发精修")
        self.assertContains(self.refinement, "普通业务修复不触发精修")

    def test_hallmark_style_route_stays_with_the_hallmark_candidates(self) -> None:
        self.assertContains(self.integration, "Hallmark 候选流程")
        self.assertContains(self.refinement, "新产品尚无设计方向时仍走")
        self.assertContains(self.refinement, "hallmark-catalog.md")

    def test_refinement_does_not_replace_the_hallmark_catalogue(self) -> None:
        self.assertContains(self.refinement, "hallmark-catalog.md")
        self.assertContains(self.hallmark, "Hallmark")
        self.assertContains(self.hallmark, "本参考只在新的产品界面没有已确认设计")

    def test_refinement_keeps_project_semantics_over_upstream_taste(self) -> None:
        self.assertContains(
            self.refinement,
            "不把示例中的强调色、字重或动画偏好当作全局规范",
        )
        self.assertContains(self.refinement, "保持项目语义色和设计约定")

    def test_refinement_records_upstream_attribution_and_licence(self) -> None:
        self.assertContains(self.refinement, "Damir Sokolovsky")
        self.assertContains(self.refinement, "https://github.com/heydamir/unslop")
        self.assertContains(self.refinement, "CC BY 4.0")

    def test_refinement_keeps_the_key_screen_delivery_contract(self) -> None:
        self.assertContainsAll(
            self.refinement,
            (
                "同视口、同数据、同状态",
                "从正常入口",
                "模拟保存注明本地模拟",
                "效率改善需另行实测",
            ),
        )

    def test_refinement_documents_the_upstream_check_semantics(self) -> None:
        self.assertContainsAll(
            self.refinement,
            ("status", "check", "update", "24 小时", "回退随包快照"),
        )


if __name__ == "__main__":
    unittest.main()

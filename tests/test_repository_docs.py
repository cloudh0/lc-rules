import importlib.util
from pathlib import Path
import re
import sys
import unittest


REPOSITORY = Path(__file__).resolve().parents[1]
INSTALLER_PATH = REPOSITORY / "skills" / "lc-rules" / "scripts" / "init_rules.py"
INSTALLER_SPEC = importlib.util.spec_from_file_location("lc_rules_docs_installer", INSTALLER_PATH)
assert INSTALLER_SPEC and INSTALLER_SPEC.loader
INSTALLER = importlib.util.module_from_spec(INSTALLER_SPEC)
sys.modules[INSTALLER_SPEC.name] = INSTALLER
INSTALLER_SPEC.loader.exec_module(INSTALLER)


class RepositoryDocumentationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.english = (REPOSITORY / "README.md").read_text(encoding="utf-8")
        self.korean = (REPOSITORY / "README.ko.md").read_text(encoding="utf-8")

    def test_default_english_and_korean_readmes_exist(self) -> None:
        self.assertIn("English | [한국어](./README.ko.md)", self.english)
        self.assertIn("[English](./README.md) | 한국어", self.korean)
        self.assertIn("## Quick start", self.english)
        self.assertIn("## 빠른 시작", self.korean)
        self.assertIn("Initialize the lc-rules skill for this project.", self.english)
        self.assertIn("lc-rules 스킬 초기화 해줘", self.korean)

    def test_readmes_only_document_ai_driven_setup(self) -> None:
        forbidden = (
            "codex plugin marketplace",
            "codex plugin add",
            "python3 skills/lc-rules/scripts/init_rules.py",
            "--accept-preserved",
            "Ready-to-copy",
            "바로 복사",
        )
        for text in (self.english, self.korean):
            for value in forbidden:
                with self.subTest(value=value):
                    self.assertNotIn(value, text)
            self.assertIsNone(
                re.search(
                    r"(?im)^\s*(?:git\s+clone|codex\s+plugin|python3\s+.+init_rules\.py|"
                    r".*--apply|.*--accept-preserved)",
                    text,
                )
            )
            fenced_languages = re.findall(r"(?m)^```([^\r\n]*)$", text)
            self.assertTrue(fenced_languages)
            self.assertEqual(len(fenced_languages) % 2, 0)
            self.assertTrue(
                all(
                    language.strip() == "text"
                    for language in fenced_languages[::2]
                )
            )
            self.assertTrue(
                all(not language.strip() for language in fenced_languages[1::2])
            )

        shared_outputs = (
            "AGENTS.md",
            "CLAUDE.md",
            "GEMINI.md",
            "BRANCHING.md",
            "BRANCHING.ko.md",
            "RULES.md",
            "WORKFLOW.md",
            "WORKFLOW.ko.md",
        )
        for output in shared_outputs:
            with self.subTest(output=output):
                self.assertIn(output, self.english)
                self.assertIn(output, self.korean)

    def test_bundled_guidance_matches_the_installer(self) -> None:
        guidance = INSTALLER.GUIDANCE_BLOCK.strip()
        template_root = REPOSITORY / "agent-guidance"
        for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md"):
            with self.subTest(name=name):
                self.assertEqual(
                    (template_root / name).read_text(encoding="utf-8").strip(),
                    guidance,
                )
        legacy_root = (
            REPOSITORY
            / "skills"
            / "lc-rules"
            / "assets"
            / "manual-agent-guidance"
        )
        self.assertFalse(legacy_root.exists() and any(legacy_root.iterdir()))

    def test_readmes_explain_post_initialization_branch_requests(self) -> None:
        english_terms = (
            "## After initialization",
            "Help me change this repository's branch strategy.",
            "Recommend by team profile",
            "Choose a common strategy",
            "Reuse a reference project",
            "Keep and customize the current policy",
            "Create a branch for A.",
            "rules/git/RULES.md",
            "feat/APP-123-login-recovery",
        )
        korean_terms = (
            "## 초기화 이후 요청",
            "브랜치 전략 바꿔줘",
            "팀 규모와 협업 방식에 맞춰 추천",
            "많이 사용하는 전략 중 직접 선택",
            "기준 프로젝트의 전략 재사용",
            "현재 정책 유지 또는 일부 수정",
            "A 브랜치 생성해줘",
            "rules/git/RULES.md",
            "feat/APP-123-login-recovery",
        )
        for term in english_terms:
            with self.subTest(language="english", term=term):
                self.assertIn(term, self.english)
        for term in korean_terms:
            with self.subTest(language="korean", term=term):
                self.assertIn(term, self.korean)

    def test_ai_initialization_contract_targets_all_agents(self) -> None:
        skill = (
            REPOSITORY / "skills" / "lc-rules" / "SKILL.md"
        ).read_text(encoding="utf-8")
        self.assertIn('"lc-rules 스킬 초기화 해줘"', skill)
        self.assertIn(
            "init_rules.py --target <project-root> --agent all",
            skill,
        )
        self.assertIn(
            "init_rules.py --target <project-root> --agent all --apply",
            skill,
        )
        for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md"):
            with self.subTest(name=name):
                self.assertIn(name, skill)
        self.assertIn("Always ask the user to choose one of the four", skill)
        self.assertIn("recommend route 4", skill)
        self.assertNotIn(
            "unless an explicit, established strategy already exists",
            skill,
        )

    def test_bilingual_git_guidance_covers_merge_flow(self) -> None:
        guidance_root = (
            REPOSITORY / "skills" / "lc-rules" / "assets" / "git-guidance"
        )
        workflow_en = (guidance_root / "WORKFLOW.md").read_text(encoding="utf-8")
        workflow_ko = (guidance_root / "WORKFLOW.ko.md").read_text(encoding="utf-8")
        branching_en = (guidance_root / "BRANCHING.md").read_text(encoding="utf-8")
        branching_ko = (guidance_root / "BRANCHING.ko.md").read_text(encoding="utf-8")

        for merge_method in ("Squash merge", "Merge commit", "Rebase merge"):
            with self.subTest(merge_method=merge_method):
                self.assertIn(merge_method, workflow_en)
                self.assertIn(merge_method, workflow_ko)

        korean_requests = (
            "현재 작업을 검증하고 커밋해줘.",
            "현재 작업 브랜치를 push해줘.",
            "변경 요약과 테스트 결과를 포함해서 PR 만들어줘.",
            "PR 리뷰 의견을 확인하고 수정해줘.",
            "승인과 필수 검사가 완료됐는지 확인해줘.",
            "정책에 따라 PR을 병합하고 브랜치를 정리해줘.",
        )
        for request in korean_requests:
            with self.subTest(request=request):
                self.assertIn(request, workflow_ko)

        token_pattern = r"\{\{([^{}\r\n]+)\}\}"
        self.assertEqual(
            set(re.findall(token_pattern, branching_en)),
            set(re.findall(token_pattern, branching_ko)),
        )
        for token in (
            "merge-method",
            "merge-actor-policy",
            "self-merge-policy",
            "manual-merge-exception-policy",
        ):
            with self.subTest(token=token):
                self.assertIn(token, re.findall(token_pattern, branching_en))


if __name__ == "__main__":
    unittest.main()

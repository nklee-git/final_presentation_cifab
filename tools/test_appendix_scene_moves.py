import re
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class AppendixSceneMovesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, "tools/gen_appendix.py"], cwd=ROOT, check=True)
        subprocess.run([sys.executable, "tools/build.py"], cwd=ROOT, check=True)
        cls.output = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.scene_ids = re.findall(r'<section id="([^"]+)"', cls.output)

    def test_trust_scene_follows_simulator_appendix(self):
        self.assertEqual(self.scene_ids.index("trust"), self.scene_ids.index("app-64") + 1)
        opening = re.search(r'<section id="trust"[^>]*>', self.output)
        self.assertIsNotNone(opening)
        self.assertIn('data-act="appendix"', opening.group(0))
        scene = re.search(r'<section id="trust"[\s\S]*?</section>', self.output)
        self.assertIn("APPENDIX · 시뮬레이터", scene.group(0))

    def test_ai_scene_follows_rag_appendix(self):
        self.assertEqual(self.scene_ids.index("ai"), self.scene_ids.index("app-75") + 1)
        opening = re.search(r'<section id="ai"[^>]*>', self.output)
        self.assertIsNotNone(opening)
        self.assertIn('data-act="appendix"', opening.group(0))
        scene = re.search(r'<section id="ai"[\s\S]*?</section>', self.output)
        self.assertIn("APPENDIX · RAG 에이전트", scene.group(0))

    def test_kingman_scene_follows_evidence_appendix(self):
        self.assertEqual(self.scene_ids.index("kingman"), self.scene_ids.index("app-57") + 1)
        opening = re.search(r'<section id="kingman"[^>]*>', self.output)
        self.assertIsNotNone(opening)
        self.assertIn('data-act="appendix"', opening.group(0))
        scene = re.search(r'<section id="kingman"[\s\S]*?</section>', self.output)
        self.assertIn("APPENDIX · 근거 자료", scene.group(0))

    def test_appendix_toc_has_no_expected_questions_tab(self):
        toc = re.search(r'<section id="app-52"[\s\S]*?</section>', self.output)
        self.assertIsNotNone(toc)
        self.assertNotIn("예상 질문", toc.group(0))
        self.assertNotIn('data-jump="faq"', toc.group(0))


if __name__ == "__main__":
    unittest.main()

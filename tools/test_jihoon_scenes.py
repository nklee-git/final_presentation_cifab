import json
import re
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MAIN_SCENE_IDS = [
    "infra-docker",
    "infra-local",
    "infra-azure",
    "infra-cost",
    "infra-portability",
    "infra-scale",
]
NOTES = {
    41: "팀원별로 개발 환경이 다르면 실행 결과가 달라질 수 있습니다. 이를 줄이기 위해 Docker 기반 공통 개발 환경을 사용했고, 로컬에서 반복 검증했습니다. 이후 클라우드로 전환할 수 있는 기반도 마련했습니다.",
    42: "로컬에서는 Docker Compose로 컨테이너를 실행하고, 대부분의 테스트와 검증은 로컬 환경에서 진행했습니다",
    43: "Azure 배포 단계에서 Docker 이미지를 ACR에 저장하고, Azure Files로 공유 데이터를 마운트했습니다. AKS에서 Simulator, Kafka, Flink, FastAPI, React, Poller를 실행하고 PostgreSQL은 AKS 외부의 관리형 서비스에 연결했습니다. 핵심 기술 스택은 유지하면서 실행 환경과 인프라 설정을 Azure에 맞게 전환했고, 의도한 대로 정상적으로 작동하는 것을 확인했습니다.",
    44: "프로젝트 기간 동안 운영 환경은 Azure에 유지하면서 개발과 대부분의 반복 검증은 기존 로컬 환경에서 수행해 반복 검증에 따른 추가 클라우드 사용료를 줄일 수 있었습니다.",
    45: "실제 클라우드 배포와 검증은 Azure AKS에서만 진행했지만, 컨테이너와 Kubernetes를 기반으로 구성해 다른 클라우드나 온프레미스 환경으로 전환할 수 있는 가능성을 고려했습니다.",
    46: "노드 증설만 하면 사용자가 원하는 규모에 맞춰서 확장할 수 있는 구조이기도 합니다. 이렇게 로컬에서 검증한 구조를 Azure로 전환하고, 향후 확장 가능성까지 고려했는데 저희가 만든 구조가 실제 제조 현장의 요구와 맞는지는 확인을 하고 싶었습니다.",
}


class JihoonScenesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, "tools/gen_appendix.py"], cwd=ROOT, check=True)
        subprocess.run([sys.executable, "tools/build.py"], cwd=ROOT, check=True)
        cls.output = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.jihoon_css = (ROOT / "src/scenes-jihoon.css").read_text(encoding="utf-8")
        cls.phone_css = (ROOT / "src/phone.css").read_text(encoding="utf-8")
        cls.pm_scene = (ROOT / "src/scenes/app-71.html").read_text(encoding="utf-8")
        cls.scene_ids = re.findall(r'<section id="([^"]+)"', cls.output)

    def test_six_infrastructure_scenes_are_contiguous_before_close(self):
        positions = [self.scene_ids.index(scene_id) for scene_id in MAIN_SCENE_IDS]
        self.assertEqual(positions, list(range(positions[0], positions[0] + 6)))
        self.assertLess(positions[-1], self.scene_ids.index("field"))
        self.assertNotIn("cloud", self.scene_ids)

    def test_app_scenes_are_appendix_only(self):
        self.assertTrue((ROOT / "src/scenes/cloud.html").is_file())
        for scene_id in ("mobile-maintenance", "mobile-bm", "mobile-pm"):
            self.assertNotIn(scene_id, self.scene_ids)
        for scene_id in ("app-69", "app-70", "app-71"):
            self.assertIn(scene_id, self.scene_ids)

    def test_app_screens_do_not_add_a_second_phone_frame(self):
        for scene_id in ("app-69", "app-70", "app-71"):
            match = re.search(rf'<section id="{scene_id}"[\s\S]*?</section>', self.output)
            self.assertIsNotNone(match)
            self.assertIn("ph-native-shot", match.group(0))
        self.assertIn(".ph-native-shot .ph-slice", self.phone_css)
        self.assertIn(".ph-native-shot .ph-island", self.phone_css)

    def test_pm_step_one_and_two_use_the_correct_screens(self):
        self.assertRegex(self.pm_scene, r'data-only="0" src="assets/media/image116.webp" alt="작업 이력 화면"')
        self.assertRegex(self.pm_scene, r'data-only="1" src="assets/media/image115.webp" alt="예방정비 요청 화면"')
        self.assertRegex(self.pm_scene, r'data-only="2" src="assets/media/image117.webp" alt="정비 일정 등록 화면"')

    def test_real_ppt_notes_are_connected(self):
        slides = {slide["n"]: slide for slide in json.loads((ROOT / "data/slides.json").read_text(encoding="utf-8"))}
        for slide_number, expected in NOTES.items():
            self.assertEqual(slides[slide_number]["notes"], expected)

    def test_main_infrastructure_scenes_show_everything_immediately(self):
        for scene_id in MAIN_SCENE_IDS:
            opening_tag = re.search(rf'<section id="{scene_id}"[^>]*>', self.output)
            self.assertIsNotNone(opening_tag)
            self.assertNotIn("data-steps", opening_tag.group(0))

    def test_portability_scope_is_visible(self):
        match = re.search(r'<section id="infra-portability"[\s\S]*?</section>', self.output)
        self.assertIsNotNone(match)
        self.assertIn("실제 배포·검증은 Azure AKS", match.group(0))
        self.assertIn("다른 클라우드는 전환 가능성만 고려", match.group(0))
        self.assertNotIn("다른 클라우드·온프레미스는", match.group(0))
        self.assertIn("jh-scope-callout", match.group(0))
        self.assertNotIn("AWS에서 검증", match.group(0))
        self.assertNotIn("GCP에서 검증", match.group(0))

    def test_azure_migration_uses_full_width_azure_only_layout(self):
        match = re.search(r'<section id="infra-azure"[\s\S]*?</section>', self.output)
        self.assertIsNotNone(match)
        scene = match.group(0)
        self.assertIn('class="h-l rv"', scene)
        self.assertIn("jh-migrate-azure-only", scene)
        self.assertIn("MICROSOFT AZURE", scene)
        self.assertNotIn("LOCAL ENVIRONMENT", scene)
        self.assertNotIn("jh-transfer", scene)

    def test_scale_scene_uses_korean_presentation_labels(self):
        match = re.search(r'<section id="infra-scale"[\s\S]*?</section>', self.output)
        self.assertIsNotNone(match)
        scene = match.group(0)
        self.assertIn("현재 인프라", scene)
        self.assertIn("노드 2대 → 4대로 확장", scene)
        for english in ("CURRENT INFRASTRUCTURE", "Scale-out", "Horizontal Scaling"):
            self.assertNotIn(english, scene)

    def test_cost_supporting_text_uses_label_color(self):
        rule = re.search(r"\.jh-cost-box > small\s*\{([^}]*)\}", self.jihoon_css)
        self.assertIsNotNone(rule)
        self.assertIn("color: var(--cyan)", rule.group(1))

    def test_azure_services_use_symbol_logos(self):
        match = re.search(r'<section id="infra-azure"[\s\S]*?<div class="stage">([\s\S]*?)</div><aside', self.output)
        self.assertIsNotNone(match)
        stage = match.group(1)
        for label in ("Simulator", "Kafka", "Flink", "FastAPI", "React", "Poller"):
            self.assertIn(f'aria-label="{label}"', stage)
            self.assertNotIn(f'>{label}<', stage)

    def test_portability_uses_two_column_layout_without_workload_logos(self):
        match = re.search(r'<section id="infra-portability"[\s\S]*?<div class="stage">([\s\S]*?)</div><aside', self.output)
        self.assertIsNotNone(match)
        stage = match.group(1)
        self.assertIn('class="jh-port jh-port-two-column', stage)
        self.assertNotIn("jh-workloads", stage)
        for label in ("Kafka", "Flink", "FastAPI"):
            self.assertNotIn(f'aria-label="{label}"', stage)

    def test_portability_target_labels_are_high_contrast(self):
        match = re.search(r'<section id="infra-portability"[\s\S]*?</section>', self.output)
        self.assertIsNotNone(match)
        self.assertIn("On-premise", match.group(0))
        self.assertNotIn(">On-prem<", match.group(0))
        self.assertRegex(
            match.group(0),
            r'<span class="verified"[\s\S]*?>AKS<[\s\S]*?<span class="featured"[\s\S]*?>On-premise<[\s\S]*?>EKS<[\s\S]*?>GKE<',
        )
        self.assertIn(".jh-targets > span.featured", self.jihoon_css)
        target_rule = re.search(r"\.jh-targets > span\s*\{([^}]*)\}", self.jihoon_css)
        small_rule = re.search(r"\.jh-targets small\s*\{([^}]*)\}", self.jihoon_css)
        self.assertIsNotNone(target_rule)
        self.assertIsNotNone(small_rule)
        self.assertIn("color: var(--ink)", target_rule.group(1))
        self.assertIn("color: var(--cyan)", small_rule.group(1))


if __name__ == "__main__":
    unittest.main()

import json
import tempfile
import unittest
from dataclasses import replace
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

from app.context import AccountContext
from app.pipeline import check_output, demo_events, load_events, run_daily


class PipelineStageArtifactsTest(unittest.TestCase):
    def test_stale_event_is_visible_in_stage_artifacts(self) -> None:
        day = date(2026, 7, 15)
        now = datetime.combine(day, time(18), timezone(timedelta(hours=8)))
        stale = replace(demo_events(day)[0], published_at=now - timedelta(hours=73))
        context = AccountContext.load("ai-programming")

        with tempfile.TemporaryDirectory() as directory:
            drafts = run_daily(context, day, Path(directory), [stale])
            discovery = json.loads((drafts.parent / "discovery.json").read_text(encoding="utf-8"))
            analysis = json.loads((drafts.parent / "analysis.json").read_text(encoding="utf-8"))

            self.assertEqual(len(discovery["items"]), 1)
            self.assertFalse(analysis["items"][0]["selected"])
            self.assertIn("超出 72 小时时间窗", analysis["items"][0]["rejection_reasons"])
            self.assertEqual(check_output(drafts), [])

    def test_selected_events_generate_six_page_carousels(self) -> None:
        day = date(2026, 7, 15)
        context = AccountContext.load("ai-programming")
        events = load_events(context, Path("data/ai-programming/events.json"))

        with tempfile.TemporaryDirectory() as directory:
            drafts = run_daily(context, day, Path(directory), events)

            self.assertEqual(check_output(drafts), [])
            for post in sorted(drafts.glob("post*")):
                self.assertEqual(
                    [path.name for path in sorted((post / "images").glob("*.png"))],
                    [
                        "01_cover.png",
                        "02_problem.png",
                        "03_fact.png",
                        "04_java_workflow.png",
                        "05_action.png",
                        "06_conclusion.png",
                    ],
                )
                self.assertTrue((post / "contact-sheet.png").is_file())
                plan = json.loads((post / "visual-plan.json").read_text(encoding="utf-8"))
                self.assertEqual(plan["page_count"], 6)

    def test_evergreen_skill_list_generates_seven_balanced_pages(self) -> None:
        day = date(2026, 7, 15)
        context = AccountContext.load("ai-programming")
        events = load_events(context, Path("data/ai-programming/skills-top10.json"))

        with tempfile.TemporaryDirectory() as directory:
            drafts = run_daily(context, day, Path(directory), events)

            self.assertEqual(check_output(drafts), [])
            post = drafts / "post01"
            self.assertEqual(len(list((post / "images").glob("*.png"))), 7)
            plan = json.loads((post / "visual-plan.json").read_text(encoding="utf-8"))
            self.assertEqual(plan["page_count"], 7)
            self.assertEqual(
                [page["role"] for page in plan["pages"]],
                ["cover", "skill-pair", "skill-pair", "skill-pair", "skill-pair", "skill-pair", "conclusion"],
            )


if __name__ == "__main__":
    unittest.main()

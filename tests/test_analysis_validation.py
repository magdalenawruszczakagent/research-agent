import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analysis_validation import (
    find_empty_sections,
    find_missing_sections,
    validate_model_response,
    validate_saved_note_content,
)


class AnalysisValidationTests(unittest.TestCase):
    def make_complete_analysis(self):
        titles = [
            "EXECUTIVE SUMMARY",
            "KEY CONCEPTS",
            "PEOPLE TO FOLLOW",
            "NOVEL INSIGHTS AND SIGNALS",
            "DEEPER IMPLICATIONS",
            "CONNECTIONS TO HUMAN SYSTEMS ARCHITECTURE",
            "BOOKS, FILMS, CULTURAL REFERENCES, PRODUCTS AND TOOLS",
            "QUESTIONS AND HYPOTHESES",
            "PRACTICAL EXPERIMENT OR ACTION",
            "CRITICAL ASSESSMENT",
            "IS IT WORTH THE TIME?",
            "KEY TAKEAWAY",
            "NEW BUSINESS OPPORTUNITIES",
            "HUMAN SYSTEMS ARCHITECTURE — STRATEGIC LENS",
            "QUOTES AND ATTRIBUTED IDEAS",
        ]
        return "\n\n".join(
            f"## {number}. {title}\n\nExample content."
            for number, title in enumerate(titles, start=1)
        )

    def test_complete_analysis_passes(self):
        valid, reason = validate_model_response(self.make_complete_analysis())
        self.assertTrue(valid)
        self.assertEqual(reason, "")

    def test_missing_section_is_detected(self):
        analysis = self.make_complete_analysis().replace(
            "## 10. CRITICAL ASSESSMENT\n\nExample content.", ""
        )
        self.assertEqual(find_missing_sections(analysis), [10])
        valid, reason = validate_model_response(analysis)
        self.assertFalse(valid)
        self.assertIn("10", reason)


    def test_section_with_heading_but_no_body_is_rejected(self):
        analysis = self.make_complete_analysis().replace(
            "## 8. QUESTIONS AND HYPOTHESES\n\nExample content.",
            "## 8. QUESTIONS AND HYPOTHESES\n\n## 9. PRACTICAL EXPERIMENT OR ACTION",
        )
        self.assertEqual(find_empty_sections(analysis), [8])
        valid, reason = validate_model_response(analysis)
        self.assertFalse(valid)
        self.assertIn("8", reason)

    def test_api_incomplete_status_is_rejected(self):
        valid, reason = validate_model_response(
            self.make_complete_analysis(), status="incomplete"
        )
        self.assertFalse(valid)
        self.assertIn("incomplete", reason)

    def test_max_output_tokens_incomplete_reason_is_rejected(self):
        valid, reason = validate_model_response(
            self.make_complete_analysis(),
            status="incomplete",
            incomplete_reason="max_output_tokens",
        )
        self.assertFalse(valid)
        self.assertIn("max_output_tokens", reason)

    def test_empty_analysis_is_rejected(self):
        valid, reason = validate_model_response("   ")
        self.assertFalse(valid)
        self.assertIn("empty", reason)


    def test_saved_note_with_incomplete_analysis_is_rejected(self):
        partial = self.make_complete_analysis().replace(
            "## 15. QUOTES AND ATTRIBUTED IDEAS\n\nExample content.", ""
        )
        note = f"# Example\n\n## AI Analysis\n\n{partial}\n\n## Transcript\n\nTranscript text"
        valid, reason = validate_saved_note_content(note)
        self.assertFalse(valid)
        self.assertIn("15", reason)

    def test_saved_note_with_complete_analysis_passes(self):
        note = (
            f"# Example\n\n## AI Analysis\n\n{self.make_complete_analysis()}"
            "\n\n## Transcript\n\nTranscript text"
        )
        valid, reason = validate_saved_note_content(note)
        self.assertTrue(valid)
        self.assertEqual(reason, "")

    def test_escaped_markdown_numbering_is_accepted(self):
        analysis = self.make_complete_analysis().replace(". ", r"\. ")
        self.assertEqual(find_missing_sections(analysis), [])


if __name__ == "__main__":
    unittest.main()

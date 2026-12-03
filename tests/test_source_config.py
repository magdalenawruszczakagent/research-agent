import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from prompt_modules import get_source_specific_instructions
from source_config import load_sources, parse_youtube_entries


class SourceConfigurationTests(unittest.TestCase):
    def test_only_two_sources_are_enabled(self):
        sources = load_sources(ROOT / "Research-Agent" / "sources.txt")
        self.assertEqual(len(sources), 2)
        self.assertEqual([source.name for source in sources], ["Lenny's Podcast", "The Innovation Show"])

    def test_lenny_uses_lenny_profile_and_innovation_show_uses_standard_profile(self):
        sources = load_sources(ROOT / "Research-Agent" / "sources.txt")
        self.assertEqual(sources[0].analysis_profile, "lennys_podcast")
        self.assertEqual(sources[1].analysis_profile, "standard_podcast")

    def test_youtube_entries_keep_source_metadata(self):
        source = load_sources(ROOT / "Research-Agent" / "sources.txt")[1]
        result = parse_youtube_entries(
            {
                "entries": [
                    {"id": "abc123", "title": "Episode One", "upload_date": "20261120"},
                    None,
                    {"title": "Missing ID", "upload_date": "20261119"},
                ]
            },
            source,
        )
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["source_name"], "The Innovation Show")
        self.assertEqual(result[0]["source_profile"], "standard_podcast")
        self.assertEqual(result[0]["published"], "2026-11-20T00:00:00Z")


class ConditionalPromptModuleTests(unittest.TestCase):
    def test_lenny_profile_activates_lightning_round_instructions(self):
        instructions = get_source_specific_instructions("lennys_podcast")
        self.assertIn("LENNY'S PODCAST LIGHTNING ROUND", instructions)
        self.assertIn("Do not create a new top-level numbered section", instructions)

    def test_other_podcast_does_not_receive_lightning_round_instructions(self):
        self.assertEqual(get_source_specific_instructions("standard_podcast"), "")

    def test_article_does_not_receive_lightning_round_instructions(self):
        self.assertEqual(get_source_specific_instructions("article"), "")


if __name__ == "__main__":
    unittest.main()

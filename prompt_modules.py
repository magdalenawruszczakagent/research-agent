"""Optional source-specific prompt modules."""


LENNY_LIGHTNING_ROUND_INSTRUCTIONS = """

SOURCE-SPECIFIC MODULE — LENNY'S PODCAST LIGHTNING ROUND

Apply this module only because the current source profile is Lenny's Podcast.

If a Lightning Round is present in the transcript:
- Extract the actual questions and the guest's answers in their original order.
- There are commonly five questions, but do not assume the number, exact wording or fixed question set. Capture only what is present in this episode.
- Place the Q&A in a clearly labelled subsection inside section 7: "Lenny's Lightning Round". Do not create a new top-level numbered section.
- Capture any product, app, AI tool or technology recommendation in the product-and-tools part of section 7. Distinguish a real recommendation from a casual mention.
- Keep books, films and cultural recommendations in their appropriate part of section 7. Preserve a motto or memorable quote in section 15 as well; avoid needless duplication by cross-referencing it from the Lightning Round summary.
- Keep the question and answer faithful to the transcript. Do not invent a question or fill in a missing answer.

If Lenny explicitly says that he is skipping the Lightning Round, state briefly in section 7 that the host skipped it in this episode. If the transcript simply does not contain the segment and there is no explicit indication that it was skipped, do not create an empty Lightning Round subsection.

This module must not be applied to any other podcast, article, blog or source profile.
"""


def get_source_specific_instructions(source_profile: str) -> str:
    """Return optional instructions only for the matching source profile."""
    if source_profile == "lennys_podcast":
        return LENNY_LIGHTNING_ROUND_INSTRUCTIONS
    return ""

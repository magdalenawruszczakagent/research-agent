"""Validation helpers for complete AI-generated research analyses."""

from __future__ import annotations

import re


REQUIRED_SECTION_TITLES = {
    1: "EXECUTIVE SUMMARY",
    2: "KEY CONCEPTS",
    3: "PEOPLE TO FOLLOW",
    4: "NOVEL INSIGHTS AND SIGNALS",
    5: "DEEPER IMPLICATIONS",
    6: "CONNECTIONS TO HUMAN SYSTEMS ARCHITECTURE",
    7: "BOOKS, FILMS, CULTURAL REFERENCES, PRODUCTS AND TOOLS",
    8: "QUESTIONS AND HYPOTHESES",
    9: "PRACTICAL EXPERIMENT OR ACTION",
    10: "CRITICAL ASSESSMENT",
    11: "IS IT WORTH THE TIME?",
    12: "KEY TAKEAWAY",
    13: "NEW BUSINESS OPPORTUNITIES",
    14: "HUMAN SYSTEMS ARCHITECTURE",
    15: "QUOTES AND ATTRIBUTED IDEAS",
}


def _section_heading_matches(analysis: str) -> dict[int, re.Match[str]]:
    """Locate numbered Markdown section headings in the analysis."""
    matches: dict[int, re.Match[str]] = {}
    for section_number in REQUIRED_SECTION_TITLES:
        pattern = re.compile(
            rf"(?im)^[ \t]*#{{1,6}}[ \t]*{section_number}\\?\.[ \t]+"
        )
        match = pattern.search(analysis)
        if match:
            matches[section_number] = match
    return matches


def find_missing_sections(analysis: str) -> list[int]:
    """Return required numbered sections that are absent from Markdown output."""
    if not isinstance(analysis, str):
        return list(REQUIRED_SECTION_TITLES)
    matches = _section_heading_matches(analysis)
    return [number for number in REQUIRED_SECTION_TITLES if number not in matches]


def find_empty_sections(analysis: str) -> list[int]:
    """Return sections that have a heading but no body before the next section."""
    if not isinstance(analysis, str):
        return list(REQUIRED_SECTION_TITLES)

    matches = _section_heading_matches(analysis)
    ordered = sorted(matches.items(), key=lambda item: item[1].start())
    empty: list[int] = []

    for index, (section_number, match) in enumerate(ordered):
        heading_line_end = analysis.find("\n", match.start())
        body_start = len(analysis) if heading_line_end == -1 else heading_line_end + 1
        body_end = ordered[index + 1][1].start() if index + 1 < len(ordered) else len(analysis)
        body_lines = [
            line.strip()
            for line in analysis[body_start:body_end].splitlines()
            if line.strip() and line.strip() not in {"---", "***", "___"}
        ]
        if not body_lines:
            empty.append(section_number)

    return empty


def validate_model_response(
    analysis: str,
    status: str | None = None,
    incomplete_reason: str | None = None,
) -> tuple[bool, str]:
    """Reject empty, incomplete, or structurally truncated model responses."""
    if not isinstance(analysis, str) or not analysis.strip():
        return False, "the model returned an empty analysis"

    if incomplete_reason:
        return False, f"the API marked the response incomplete: {incomplete_reason}"

    if status and status != "completed":
        return False, f"the API response status is '{status}', not 'completed'"

    missing = find_missing_sections(analysis)
    if missing:
        missing_labels = ", ".join(str(number) for number in missing)
        return False, f"required sections are missing: {missing_labels}"

    empty = find_empty_sections(analysis)
    if empty:
        empty_labels = ", ".join(str(number) for number in empty)
        return False, f"required sections have no content: {empty_labels}"

    return True, ""


def validate_saved_note_content(note_content: str) -> tuple[bool, str]:
    """Validate only the AI analysis portion of an Obsidian research note."""
    if not isinstance(note_content, str):
        return False, "the saved note content is not text"

    analysis_marker = "## AI Analysis"
    transcript_marker = "## Transcript"
    if analysis_marker not in note_content or transcript_marker not in note_content:
        return False, "the saved note is missing the AI Analysis or Transcript marker"

    try:
        _, remaining = note_content.split(analysis_marker, 1)
        analysis, _ = remaining.split(transcript_marker, 1)
    except ValueError:
        return False, "the saved note structure is incomplete"

    return validate_model_response(analysis)

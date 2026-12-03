"""Configuration and parsing helpers for Research Agent content sources."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class SourceConfig:
    """A configured source and the analysis profile used for its content."""

    name: str
    source_type: str
    analysis_profile: str
    url: str


def load_sources(path: str | Path = "Research-Agent/sources.txt") -> list[SourceConfig]:
    """Load enabled sources from a pipe-delimited text file.

    Each non-comment line must contain:
    name | source_type | analysis_profile | url
    """
    source_path = Path(path)
    if not source_path.exists():
        raise FileNotFoundError(f"Source configuration not found: {source_path}")

    sources: list[SourceConfig] = []
    seen_urls: set[str] = set()

    for line_number, raw_line in enumerate(source_path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        parts = [part.strip() for part in line.split("|", maxsplit=3)]
        if len(parts) != 4 or not all(parts):
            raise ValueError(
                f"Invalid source configuration on line {line_number}. "
                "Expected: name | source_type | analysis_profile | url"
            )

        source = SourceConfig(
            name=parts[0],
            source_type=parts[1].lower(),
            analysis_profile=parts[2].lower(),
            url=parts[3],
        )

        if source.url in seen_urls:
            raise ValueError(f"Duplicate source URL on line {line_number}: {source.url}")
        seen_urls.add(source.url)
        sources.append(source)

    return sources


def parse_youtube_entries(channel_info: dict[str, Any], source: SourceConfig) -> list[dict[str, str]]:
    """Convert yt-dlp channel entries into normalized Research Agent records."""
    videos: list[dict[str, str]] = []

    for entry in channel_info.get("entries") or []:
        if not entry:
            continue

        video_id = entry.get("id")
        if not video_id:
            continue

        raw_date = entry.get("upload_date") or ""
        if len(raw_date) == 8 and raw_date.isdigit():
            published = f"{raw_date[:4]}-{raw_date[4:6]}-{raw_date[6:8]}T00:00:00Z"
        else:
            published = ""

        videos.append(
            {
                "id": video_id,
                "title": entry.get("title") or "Untitled video",
                "published": published,
                "url": entry.get("webpage_url") or f"https://www.youtube.com/watch?v={video_id}",
                "source_name": source.name,
                "source_type": source.source_type,
                "source_profile": source.analysis_profile,
            }
        )

    return videos

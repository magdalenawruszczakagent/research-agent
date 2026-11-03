
import ast
from pathlib import Path
import os
from openai import OpenAI

MAIN_FILE = Path("main.py")
RESEARCH_FOLDER = Path("Research-Agent/03 Research")

def load_analyses():
    analyses = []

    for file_path in RESEARCH_FOLDER.glob("*.md"):
        if "Daily Research Briefing" in file_path.name:
            continue

        content = file_path.read_text(encoding="utf-8")

        if "## Transcript" not in content and "## Transkrypt" not in content:
            continue

        metadata = {}
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                for line in parts[1].splitlines():
                    if ":" in line:
                        key, value = line.split(":", 1)
                        metadata[key.strip()] = value.strip().strip('"')

        if "## AI Analysis" in content:
            analysis = content.split("## AI Analysis", 1)[1]
        elif "## Streszczenie AI" in content:
            analysis = content.split("## Streszczenie AI", 1)[1]
        else:
            continue

        for heading in ("## Transcript", "## Transkrypt"):
            if heading in analysis:
                analysis = analysis.split(heading, 1)[0]

        analysis = analysis.strip()
        if not analysis or "Oczekuje na analizę" in analysis:
            continue

        analyses.append({
            "source_id": metadata.get("source_id", file_path.stem),
            "title": metadata.get("title", file_path.stem),
            "url": metadata.get("url", ""),
            "analysis": analysis,
        })

    return analyses


def main():
    analyses = load_analyses()
    print(f"Znaleziono analiz: {len(analyses)}")

    if len(analyses) < 2:
        print("Potrzebne są co najmniej dwie analizy.")
        return

    source_materials = "\n\n".join(
        f"SOURCE ID: {item['source_id']}\n"
        f"TITLE: {item['title']}\n"
        f"URL: {item['url']}\n"
        f"INDIVIDUAL ANALYSIS:\n{item['analysis']}"
        for item in analyses
    )

    prompt = f"""
You are a research curator, not a summarizer.

Keep every source independent. Do not rewrite the individual analyses.
Create a SHORT cross-source index, maximum 500 words.

Include only:
1. Potential connections between sources, with each source title named.
2. Contradictions or differences, if any.
3. New questions worth investigating.
4. Links to the original source notes.

Do not force connections. If there is no meaningful connection, say so.
Never present an insight from one source as if multiple sources supported it.
Do not repeat the full source analyses.

Write in English.

SOURCE MATERIALS:
{source_materials}
"""

    client = OpenAI()
    response = client.responses.create(
        model="gpt-6-luna",
        input=prompt,
        max_output_tokens=1500,
    )
    synthesis = response.output_text.strip()

    if not synthesis:
        print("AI returned an empty synthesis. No report saved.")
        return

    from datetime import datetime
    today = datetime.now().strftime("%Y-%m-%d")
    output_path = RESEARCH_FOLDER / f"{today} - Cross-Source Synthesis.md"

    report = (
        f"# Cross-Source Synthesis — {today}\n\n"
        f"Sources analyzed: {len(analyses)}\n\n"
        f"{synthesis}\n\n"
        "## Source Register\n\n"
        + "\n".join(
            f"- [{item['title']}]({item['url']}) — ID: `{item['source_id']}`"
            for item in analyses
        )
    )

    output_path.write_text(report, encoding="utf-8")
    print(f"Cross-source synthesis saved: {output_path}")


if __name__ == "__main__":
    main()

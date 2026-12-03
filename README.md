# Research Agent

**From information overload to structured knowledge, strategic insights and new opportunities.**

Research Agent is a **personal AI-powered research product** for discovering, analyzing and organizing useful ideas from selected information sources.

It is built for **personal use, not for commercial sale**. Its purpose is to turn a stream of podcasts and other research material into a structured, traceable knowledge base that supports learning, product discovery and better strategic thinking.

The goal is not simply to summarize more content. It is to identify what matters, understand why it matters and surface ideas worth exploring.

## Product vision

Build a dependable personal research assistant that helps me:

1. **Discover new ideas** — identify meaningful concepts, people, emerging signals and recommendations.
2. **Build a knowledge base** — preserve source-linked insights and original material in Obsidian.
3. **Save time** — reduce the effort required to find, review and organize relevant information.

Research Agent is also a practical environment for exploring AI-assisted product development, workflow automation, structured reasoning and human–AI collaboration.

## What it does

The current implementation:

- Collects video metadata from configured YouTube channels.
- Retrieves available YouTube transcripts.
- Creates an independent AI analysis for each source.
- Identifies key concepts, people, books, films, publications, products and tools when present.
- Distinguishes explicit recommendations from products that are merely mentioned or used as examples.
- Extracts novel insights, emerging signals, questions and hypotheses.
- Explores potential business opportunities without presenting speculation as validated demand.
- Examines relevant implications through a Human Systems Architecture perspective.
- Preserves source attribution and the original transcript.
- Saves structured research notes in Obsidian.

Source coverage and collection methods will be expanded gradually. The current implementation supports YouTube channel collection; other source types are not yet active.

## Enabled sources

Only two sources are enabled in `Research-Agent/sources.txt`:

- [Lenny's Podcast](https://www.youtube.com/@LennysPodcast/videos) — uses the `lennys_podcast` profile and conditionally activates the Lightning Round module.
- [The Innovation Show](https://www.youtube.com/@TheInnovationShow/videos) — uses the standard podcast profile; Lenny-specific instructions are not applied.

Other sources previously considered (OpenAI, Anthropic, Microsoft AI News and Anthropic Engineering) are intentionally not enabled yet.

## Analysis framework

Each material is analyzed independently using a consistent **15-section framework**. It combines evidence-based extraction with strategic interpretation.

The analysis covers executive summary, key concepts, people, novel signals, deeper implications, Human Systems Architecture, books and cultural references, products and tools, hypotheses, practical actions, critical assessment, relevance, key takeaway, business opportunities and attributed quotes.

It distinguishes **what the source states**, **what can reasonably be inferred** and **what remains a hypothesis**. It does not force a topic or connection when the source does not support it.

### Source-specific analysis

The 15-section core applies across sources. Additional instructions are activated only when the source profile makes them relevant.

For Lenny's Podcast, the conditional Lightning Round module extracts the questions and guest answers when that segment is present, including product and tool recommendations. It does not assume that every episode contains the segment or exactly the same five questions. The module is skipped for The Innovation Show and all other source profiles.

Product and tool recommendations are captured in the common products-and-tools part of section 7 for any source, but the analysis distinguishes explicit recommendations, personal use and casual mentions.

## How it works

```text
Configured YouTube sources
          |
          v
Source-specific collection
          |
          v
Transcript retrieval
          |
          v
Independent AI analysis
          |
          +---- Key concepts, people and recommendations
          +---- Novel insights and signals
          +---- Books, films, products and tools
          +---- Business opportunities and hypotheses
          +---- Human Systems Architecture implications
          +---- Quotes and source attribution
          |
          v
Structured, source-linked Obsidian note
```

The core workflow keeps materials separate: **one source, one independent analysis**. Cross-source synthesis is not part of the active workflow. The legacy synthesis code is retained in the repository but is not called by the main run.

## Quality: software tests and AI evals

Research Agent is being developed with a **Vibe Engineering** approach: AI can help design and implement changes, while product requirements, verification and quality decisions remain human-owned.

Two complementary quality mechanisms are kept separate:

- **Software tests** verify that the code behaves correctly. Current unit tests cover source configuration, source metadata, conditional prompt routing, analysis completeness and validation of saved notes.
- **AI evals** assess the quality of model outputs — for example, summary quality, new-content detection, people and concept detection, source attribution, signal detection, quote accuracy and product-recommendation accuracy. A representative golden dataset and scoring workflow are still on the roadmap; software unit tests are not presented as AI evals.

The analysis pipeline requests up to 8,000 output tokens and validates that all 15 numbered sections are present before accepting an analysis. If the API reports an incomplete response or required sections are missing, the result is not saved as a successful analysis. Previously processed notes with missing sections are eligible for automatic retry.

## Running and testing

Run the application from the repository root:

```powershell
python main.py
```

Run the unit tests:

```powershell
python -m unittest discover -s tests -v
```

The application processes at most one unprocessed video per run to preserve the existing workload and cost limit.

## Technology

- Python
- OpenAI API
- `yt-dlp`
- YouTube Transcript API
- `requests` and BeautifulSoup
- Obsidian
- Git and GitHub

## Product principles

- **Evidence before interpretation.**
- **One source, one independent analysis.**
- **Preserve source attribution and original material.**
- **Distinguish facts, interpretations and hypotheses.**
- **Prefer meaningful insights over generic summaries.**
- **Do not invent quotes, recommendations or evidence.**
- **Use source-specific logic only when the source supports it.**
- **Optimize for useful outcomes, not output volume.**
- **Human ownership, AI-assisted execution.**

## Current status

**Personal product in active development.**

The two-channel configuration, source metadata handling, conditional Lenny prompt module, independent AI analysis and Obsidian-saving workflow are implemented. The current unit test suite verifies configuration, prompt routing and analysis-completeness checks. End-to-end validation of Lenny's Lightning Round and the broader AI eval framework remain future work.

## Repository structure

```text
research-agent/
├── main.py
├── source_config.py
├── prompt_modules.py
├── analysis_validation.py
├── README.md
├── synthesis.py                  # retained, not part of the active workflow
├── tests/
│   ├── test_source_config.py
│   └── test_analysis_validation.py
├── .gitignore
└── Research-Agent/
    └── sources.txt
```

The Obsidian vault also contains product documentation, knowledge notes and independent research notes. Personal research notes and transcripts should remain private and should not be added to the public Git repository.

## Roadmap

1. Stabilize the complete 15-section analysis and prevent partial results from being marked as successful.
2. Validate the Lenny's Podcast Lightning Round end to end.
3. Build a structured AI eval framework and representative golden dataset.
4. Improve source coverage using configurable, source-appropriate collectors.
5. Improve traceability, reliability, cost visibility and the Obsidian research experience.

---

*Research Agent — a personal AI research and discovery product.*

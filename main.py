import os
import re
import xml.etree.ElementTree as ET

import requests
import yt_dlp
from bs4 import BeautifulSoup
from openai import OpenAI
from urllib.parse import urljoin
from youtube_transcript_api import YouTubeTranscriptApi

from analysis_validation import validate_model_response, validate_saved_note_content
from prompt_modules import get_source_specific_instructions
from source_config import load_sources, parse_youtube_entries

client = OpenAI()




def load_ids(filename):

    if not os.path.exists(filename):

        return set()



    with open(filename, "r", encoding="utf-8") as file:

        return {

            line.strip()

            for line in file

            if line.strip()

        }





def save_ids(ids, filename):
    with open(filename, "w", encoding="utf-8") as file:
        for item in sorted(ids):
            file.write(item + "\n")





def load_seen_youtube():

    return load_ids("seen_youtube.txt")





def save_seen_youtube(seen):

    save_ids(seen, "seen_youtube.txt")





def load_processed_youtube():

    return load_ids("processed_youtube.txt")





def save_processed_youtube(processed):

    save_ids(processed, "processed_youtube.txt")


def collect_content(source):

    print(f"🔎 Checking: {source}")

    articles = []

    if "youtube.com" in source:

        print("YouTube source detected.")

        return articles

    try:

        response = requests.get(source, timeout=15)

        response.raise_for_status()

    except requests.exceptions.RequestException as error:

        print(f"Could not fetch source {source}: {error}")

        return articles

    print(f"Status: {response.status_code}")



    if response.status_code == 200:



        links = find_links(response.text)

        article_links = filter_links(links)



        print(f"Found {len(article_links)} article links.")

        for article_url in article_links:

            article_html = fetch_article(article_url)



            if article_html:



                article_title = extract_title(article_html)

                article_text = extract_text(article_html)



                article = {

                    "title": article_title,

                    "url": article_url,

                    "text": article_text

                }



                articles.append(article)



                print(f"Title: {article_title}")

                print(f"Text length: {len(article_text)} characters")

        # print(f"Found {len(links)} links.")



        # for link in links:

        #     href = link.get("href")





    return articles



def find_links(html):

    soup = BeautifulSoup(html, "html.parser")

    links = soup.find_all("a")



    return links





def filter_links(links):

    article_links = []



    for link in links:

        href = link.get("href")



        if href and "/engineering/" in href:

            article_links.append(urljoin("https://www.anthropic.com", href))



    return article_links



def fetch_article(url):

    print(f"Fetching: {url}")



    try:

        response = requests.get(url, timeout=15)
        response.raise_for_status()
        print(f"Article status: {response.status_code}")
        return response.text



    except requests.exceptions.RequestException as error:

        print(f"Could not fetch article: {error}")



    return None

def extract_text(html):

    soup = BeautifulSoup(html, "html.parser")



    for element in soup(["script", "style", "nav", "footer", "header"]):

        element.decompose()



    text = soup.get_text(separator=" ", strip=True)



    return text

def extract_title(html):

    soup = BeautifulSoup(html, "html.parser")



    return soup.title.string

def get_youtube_rss(channel_id):

    rss_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"



    response = requests.get(rss_url, timeout=10)

    response.raise_for_status()



    root = ET.fromstring(response.text)



    videos = []



    namespace = {

        "yt": "http://www.youtube.com/xml/schemas/2015",

        "atom": "http://www.w3.org/2005/Atom"

    }



    for entry in root.findall("atom:entry", namespace):

        video_id = entry.find("yt:videoId", namespace).text

        title = entry.find("atom:title", namespace).text

        published = entry.find("atom:published", namespace).text



        videos.append({

            "id": video_id,

            "title": title,

            "published": published,

            "url": f"https://www.youtube.com/watch?v={video_id}"

        })



    return videos

def get_transcript(video_id):
    try:
        api = YouTubeTranscriptApi()
        transcript = api.fetch(video_id)
        transcript_text = " ".join(snippet.text for snippet in transcript)
        if not transcript_text.strip():
            raise ValueError("The transcript is empty.")
        return transcript_text
    except Exception as error:
        print(f"Could not fetch transcript for {video_id}: {error}")
        return None





def save_to_obsidian(article):

    folder = "Research-Agent/03 Research"



    os.makedirs(folder, exist_ok=True)



    safe_title = re.sub(

        r'[<>:"/\\|?*]',

        "",

        article["title"]

    )



    filename = f'{article["date"][:10]} - {safe_title}.md'

    filepath = os.path.join(folder, filename)



    if os.path.exists(filepath):

        print(f"Research note already exists — skipping: {filepath}")

        return



    title_yaml = article["title"].replace("\\\\", "\\\\\\\\").replace('"', '\\\\"')



    content = f"""---

title: "{title_yaml}"

date: "{article["date"]}"

source: "{article.get('source_name', 'YouTube')}"

source_type: "{article.get('source_type', 'youtube')}"

source_profile: "{article.get('source_profile', 'standard_podcast')}"

source_id: "{article["source_id"]}"

url: "{article["url"]}"

status: "analyzed"

---



# {article["title"]}



- **Date:** {article["date"]}

- **Source:** [{article.get('source_name', 'YouTube')}]({article["url"]})

- **Source ID:** `{article["source_id"]}`



## AI Analysis



## Transcript



{article["transcript"]}

"""



    with open(filepath, "w", encoding="utf-8") as file:

        file.write(content)



    print(f"Research note saved: {filepath}")



def build_analysis_prompt(article):

    prompt = fr"""

Jesteś Research Agentem, który monitoruje świat AI i technologii.



Przeanalizuj poniższy materiał pod kątem tego, co warto przekazać użytkowniczce.

PRIORYTETY:

\- AI agents i systemy agentowe.

\- Human Systems Architecture i współpraca ludzi z agentami.

\- AI-native software development i zmiana roli developerów.

\- Product discovery, platform engineering i transformacja organizacji.

\- Ważne nowe idee, osoby i książki, które warto poznać.

\- Zachowuj pochodzenie każdej informacji i nie łącz faktów z różnych źródeł.

\- Jeśli materiał nie zawiera dowodów, zaznacz to wyraźnie.

Nie streszczaj wszystkiego jednakowo.

Oddziel informacje naprawdę nowe i ważne od ogólnego tła.

Jeśli materiał wnosi niewiele nowego, powiedz to wprost.

Nie dopasowuj na siłę treści do priorytetów, jeśli materiał ich nie dotyczy.



Tytuł: {article["title"]}

Data: {article["date"]}

URL: {article["url"]}

Source ID: {article["source_id"]}

Transkrypt:

{article["transcript"]}





Prepare the analysis in English using the following sections.



1\. EXECUTIVE SUMMARY

Summarize the material in 3–5 concise bullet points. Focus on the most important ideas, not a chronological retelling.



2\. KEY CONCEPTS

Identify important concepts and explain them briefly. Include only concepts that add useful understanding.



3\. PEOPLE TO FOLLOW

List notable people mentioned, explain their relevance, and identify what they are known for in the context of this material. Do not invent missing details.



4\. NOVEL INSIGHTS AND SIGNALS

Identify ideas, emerging trends, meaningful changes, or unexpected observations worth tracking.

Distinguish genuinely new insights from familiar background information. If nothing meaningfully new emerges, say so.



5\. DEEPER IMPLICATIONS

Explain what the material may mean for leadership, teams, product discovery, platform engineering, AI-native development, and human–AI collaboration, but only where relevant.

Go beyond restating the speaker's points. Explain the underlying mechanism, trade-offs, and possible consequences.

Clearly distinguish the speaker's claims from your own interpretation.



6\. CONNECTIONS TO HUMAN SYSTEMS ARCHITECTURE

Where relevant, explore implications for how humans and AI agents collaborate, how authority and responsibility are distributed, and how organizations create conditions for discovery.

Do not force connections if the material does not support them.



7\. BOOKS, FILMS, CULTURAL REFERENCES, PRODUCTS AND TOOLS



Extract all identifiable references to:

\- Books and their authors

\- Films and documentaries

\- TV series

\- Articles and other publications

\- People whose work or ideas are referenced

\- AI products, applications, agents, software, developer tools, platforms and relevant hardware



For products and tools, distinguish clearly between:

1\. Explicit recommendations or endorsements

2\. Products the speaker says they personally use

3\. Products merely mentioned, compared or used as examples



For each relevant product or tool, capture its exact name, category, the person who recommended or mentioned it, the stated use case, and the reason given. Do not describe a product as recommended unless the speaker explicitly recommends or endorses it.



For books, films and cultural references, distinguish between:

1\. Explicit recommendations

2\. Mentioned works

3\. References used as examples or illustrations



Do not require an explicit recommendation. A brief mention may still be worth capturing when it is identifiable and relevant.



Identify the title, creator and product name whenever possible. Never invent missing titles, authors, product details or reasons for recommendation.



8\. QUESTIONS AND HYPOTHESES

Generate up to three thoughtful questions or hypotheses inspired by the material.

Explain what evidence would help validate or reject each hypothesis. Label these as hypotheses, not established facts.



9\. PRACTICAL EXPERIMENT OR ACTION

Suggest one small, realistic experiment or action if the material offers a useful opportunity.

State what to test and what evidence would indicate a useful result. If no action is justified, explain why.



10\. CRITICAL ASSESSMENT

Assess the strength and limitations of the material. Distinguish evidence, personal opinion, anecdote, and speculation.

Do not treat a single interview or anecdote as proof of a general rule.



11\. IS IT WORTH THE TIME?

Give a clear recommendation: high, medium, or low priority. Explain who would benefit most and what, if anything, makes the material worth their time.



12\. KEY TAKEAWAY

State one concise, memorable statement capturing the most valuable insight. Continue with sections 13–15; this is not the end of the full analysis.



13\. NEW BUSINESS OPPORTUNITIES



Analyze the material for potential new business opportunities.



Look for:

\- New products, services, and revenue models.

\- Unmet customer needs and emerging market opportunities.

\- Opportunities to use AI to create new value, not only reduce costs.

\- Potential business models enabled by AI agents and automation.

\- New ways to create competitive advantage.

\- Small experiments that could validate a business opportunity.



For each relevant opportunity, explain:

\- Opportunity: What could be created or changed?

\- Evidence: What in the source supports this idea?

\- Interpretation: Why could this matter commercially?

\- Hypothesis: What would need to be tested?

\- Potential value: Who could benefit and how?



Do not invent market demand or claim that an opportunity is validated.

If the material offers no meaningful business opportunity, say so.



OPPORTUNITY QUALITY FILTER



Only identify opportunities that offer a meaningful insight.



For each opportunity, assess:



\- Strategic relevance: Does it connect to a meaningful business need or market change?

\- Evidence strength: Is it supported by the source, or is it only an interpretation?

\- Differentiation: Is the opportunity genuinely distinctive, or is it generic AI advice?

\- Potential value: Could it create measurable customer or business value?

\- Experimentability: Can the idea be tested through a small, realistic experiment?



Prioritize a maximum of three opportunities.



Rank them by potential strategic value and strength of evidence.



Clearly label speculative ideas as hypotheses.



Do not generate opportunities just to fill the section.

A well-supported conclusion that no significant opportunity was identified is better than a generic suggestion.



14\. HUMAN SYSTEMS ARCHITECTURE — STRATEGIC LENS



Analyze the material through the perspective of Human Systems Architecture.



Explore, where relevant:

\- How humans and AI agents could work together.

\- Who owns the agent relationship, its purpose and its goals; whether the source explicitly frames the human as the principal or owner.

\- What the source says about the agent working for the user, serving the user's interests, and the boundaries set by the provider (for example, guardrails, policies or a charter).

\- How roles, responsibilities, decision-making and authority may change.

\- How teams and organizations should adapt to AI capabilities.

\- Where human judgment, creativity and accountability remain essential.

\- How organizations can move from task automation towards new ways of creating value.

\- How AI changes organizational structures, workflows and operating models.



Distinguish:

\- Evidence: What the source actually demonstrates or states.

\- Interpretation: What the material may imply for human–AI systems.

\- Hypothesis: What new organizational model or way of working could be explored.



Do not force a Human Systems Architecture connection when the source does not support one.

15\. QUOTES AND ATTRIBUTED IDEAS



Extract memorable quotes and statements.



Do not reduce distinctive principles, product philosophies or memorable first-hand statements to paraphrases alone. Preserve their exact wording when it is available in the transcript.



Pay special attention to:

\- Statements that express who the agent works for, who owns or controls the agent relationship, and how human authority relates to provider guardrails.

\- Statements that express how a human should adapt their own way of working to help an agent perform effectively (for example, providing context, preparing the work environment, structuring tasks or delegating).

\- Contrasting philosophies of human–agent collaboration. Keep each speaker's position distinct; do not merge different viewpoints into one generic conclusion.

\- Quotes attributed to other people

\- Famous quotations referenced by the speaker

\- Original observations made by the speaker



For each quote identify:

\- Exact wording, if available in transcript

\- Original author

\- Person who referenced the quote

\- Context

\- Why it matters



When a distinctive quote is central to the Human Systems Architecture analysis, include it both in section 14 as a clearly attributed first-hand principle and in this quotes section. Do not rely on a paraphrase in place of the original wording.



Never attribute a quotation to the wrong person.

Distinguish direct quotations from paraphrases.



GENERAL RULES

\- All 15 numbered sections are mandatory. Do not omit a section. If a section has no relevant evidence, keep its heading and state briefly that the source does not provide relevant information.

\- Complete all 15 sections. Do not stop after the most interesting sections or end the response mid-sentence.

\- Do not invent facts, quotes, people, books, or recommendations.

\- State explicitly when information is unknown or unsupported.

\- Prefer depth and useful implications over length.

\- Avoid generic advice and obvious observations.

\- Do not force every topic into every analysis.

\- Use the original transcript as the source of truth.

\- Keep the analysis in English, regardless of the transcript language.



"""

    prompt += get_source_specific_instructions(article.get("source_profile", ""))

    return prompt

MAX_AI_ANALYSES = 3

MAX_OUTPUT_TOKENS = 8000

ai_analyses_count = 0

MAX_COST_PER_ANALYSIS_USD = 0.02

def analyze_article(article):





    if ai_analyses_count >= MAX_AI_ANALYSES:

        print("⛔ Osiągnięto limit analiz AI.")

        return None







    prompt = build_analysis_prompt(article)

    if len(prompt) > 120000:

        print("⛔ Prompt jest zbyt długi. Analiza zatrzymana.")

        return None



    print("🧠 Przygotowano materiał do analizy AI.")





    return prompt





def call_ai(prompt):

    global ai_analyses_count



    if ai_analyses_count >= MAX_AI_ANALYSES:

        print("⛔ Osiągnięto limit wywołań API.")

        return None



    if not prompt:

        print("⛔ Brak promptu. Pomijam wywołanie API.")

        return None

    estimated_input_tokens = len(prompt) // 3

    estimated_input_cost = estimated_input_tokens * 0.10 / 1_000_000

    estimated_output_cost = MAX_OUTPUT_TOKENS * 0.50 / 1_000_000

    estimated_total_cost = estimated_input_cost + estimated_output_cost

    print(f"Szacowany koszt analizy: ${estimated_total_cost:.6f}")

    if estimated_total_cost > MAX_COST_PER_ANALYSIS_USD:

        print("⛔ Przekroczono limit kosztu. Nie wysyłam żądania API.")

        return None

    try:

        print("🤖 Wysyłam jeden materiał do modelu GPT-6 Luna...")

        print(f"Długość promptu wysyłanego do AI: {len(prompt)} znaków")

        response = client.responses.create(

            model="gpt-6-luna",

            input=prompt,

            max_output_tokens=MAX_OUTPUT_TOKENS

        )

        analysis = response.output_text

        response_status = getattr(response, "status", None)
        incomplete_details = getattr(response, "incomplete_details", None)
        incomplete_reason = getattr(incomplete_details, "reason", None)
        is_valid, validation_message = validate_model_response(
            analysis,
            status=response_status,
            incomplete_reason=incomplete_reason,
        )
        if not is_valid:
            print(f"⚠️ Analysis rejected — not saving a partial result: {validation_message}")
            return None

        usage = getattr(response, "usage", None)
        if usage is not None:
            input_tokens = getattr(usage, "input_tokens", None)
            output_tokens = getattr(usage, "output_tokens", None)
            print(f"Zużycie tokenów — input: {input_tokens}, output: {output_tokens}")

        if not analysis or not analysis.strip():

            print("⚠️ Model zwrócił pustą analizę.")

            return None

        ai_analyses_count += 1
        print("✅ Analiza zakończona.")

        return analysis



    except Exception as e:

        print(f"⛔ Błąd API: {e}")

        return None





def update_obsidian_analysis(article, analysis):

    folder = "Research-Agent/03 Research"



    safe_title = re.sub(

        r'[<>:"/\\|?*]',

        "",

        article["title"]

    )



    filename = f'{article["date"][:10]} - {safe_title}.md'

    filepath = os.path.join(folder, filename)



    if not os.path.exists(filepath):

        print(f"Research note not found: {filepath}")

        return False



    with open(filepath, "r", encoding="utf-8") as file:

        content = file.read()



    analysis_marker = "## AI Analysis"

    transcript_marker = "## Transcript"



    if analysis_marker not in content or transcript_marker not in content:

        print("Required note sections not found.")

        return False



    before_analysis, remaining = content.split(analysis_marker, 1)

    _, transcript_content = remaining.split(transcript_marker, 1)



    content = (

        before_analysis

        + analysis_marker

        + "\n\n"

        + analysis.strip()

        + "\n\n"

        + transcript_marker

        + transcript_content

    )



    content = content.replace(

        'status: "collected"',

        'status: "analyzed"'

    )



    with open(filepath, "w", encoding="utf-8") as file:

        file.write(content)



    print("AI analysis updated successfully.")

    return True





    print()

def existing_note_has_complete_analysis(video):
    """Check whether an already-processed video has all 15 analysis sections.

    This allows previously saved, truncated notes to be retried automatically.
    """
    folder = "Research-Agent/03 Research"
    safe_title = re.sub(r'[<>:"/\\|?*]', "", video.get("title") or "Untitled video").strip()
    published_date = (video.get("published") or "")[:10]
    if not published_date:
        return False

    filepath = os.path.join(folder, f"{published_date} - {safe_title}.md")
    if not os.path.exists(filepath):
        return False

    try:
        with open(filepath, "r", encoding="utf-8") as file:
            content = file.read()
    except OSError as error:
        print(f"Could not inspect existing research note {filepath}: {error}")
        return False

    is_valid, _ = validate_saved_note_content(content)
    return is_valid


def main():
    print("🎧 Research Agent — checking configured YouTube sources")

    sources = load_sources()
    if not sources:
        print("No enabled sources found in Research-Agent/sources.txt")
        return

    ydl_opts = {
        "extract_flat": False,
        "quiet": True,
        "playlistend": 20,
        "ignoreerrors": True,
    }

    videos = []
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        for source in sources:
            if source.source_type != "youtube":
                print(f"Skipping unsupported source type '{source.source_type}': {source.name}")
                continue

            print(f"\n🔎 Checking source: {source.name}")
            try:
                channel_info = ydl.extract_info(source.url, download=False)
                source_videos = parse_youtube_entries(channel_info or {}, source)
                videos.extend(source_videos)
                print(f"Found {len(source_videos)} videos from {source.name}.")
            except Exception as error:
                print(f"Could not collect {source.name}: {error}")

    if not videos:
        print("No videos were collected from the configured sources.")
        return

    print(f"\nTotal videos discovered: {len(videos)}")

    seen_youtube = load_seen_youtube()
    processed_youtube = load_processed_youtube()

    for video in videos:
        video_id = video["id"]
        if video_id in seen_youtube:
            print(f"👀 ALREADY SEEN [{video['source_name']}]: {video['title']}")
        else:
            print(f"🆕 NEW [{video['source_name']}]: {video['title']}")
        seen_youtube.add(video_id)

    save_seen_youtube(seen_youtube)

    # Process one item per run to preserve the existing cost and workload limit.
    # Oldest unprocessed item is selected first so one active channel does not
    # continually jump ahead of the other channel's backlog.
    new_videos = []
    for video in videos:
        if video["id"] not in processed_youtube:
            new_videos.append(video)
        elif not existing_note_has_complete_analysis(video):
            print(
                "🔁 Previously processed item has a missing or incomplete analysis; "
                f"scheduling it for retry: {video['title']}"
            )
            new_videos.append(video)

    new_videos.sort(key=lambda video: video.get("published") or "9999-99-99", reverse=False)

    if not new_videos:
        print("No unprocessed videos found.")
        return

    video = new_videos[0]
    print(f"\n📝 Processing: {video['title']} — {video['source_name']}")

    transcript_text = get_transcript(video["id"])
    if not transcript_text:
        print("⛔ Transcript unavailable. This video remains eligible for a later retry.")
        return

    article = {
        "source_id": video["id"],
        "source_type": video["source_type"],
        "source_name": video["source_name"],
        "source_profile": video["source_profile"],
        "title": video["title"],
        "date": video["published"],
        "url": video["url"],
        "transcript": transcript_text,
    }

    analysis_prompt = analyze_article(article)
    if analysis_prompt is None:
        print("⛔ Analysis skipped because a configured limit was reached.")
        return

    print("Prompt length:", len(analysis_prompt))
    analysis = call_ai(analysis_prompt)
    if not analysis:
        print("⛔ AI analysis did not return a usable result.")
        return

    save_to_obsidian(article)
    saved = update_obsidian_analysis(article, analysis)

    if not saved:
        print("⚠️ Could not save the analysis. The video remains eligible for a later retry.")
        return

    processed_youtube.add(video["id"])
    save_processed_youtube(processed_youtube)

    print("✅ Analysis and Obsidian save completed.")
    print("Source:", article["source_name"])
    print("Title:", article["title"])
    print("Date:", article["date"])
    print("URL:", article["url"])
    print("Transcript length:", len(article["transcript"]))


def build_daily_briefing():

    """Collect today's research notes into one briefing in Obsidian."""

    from pathlib import Path

    from datetime import datetime



    research_folder = Path("Research-Agent/03 Research")

    today = datetime.now().strftime("%Y-%m-%d")

    briefing_path = research_folder / f"{today} - Daily Research Briefing.md"



    if not research_folder.exists():

        print(f"Research folder not found: {research_folder}")

        return



    notes = []



    for file_path in research_folder.glob(f"{today} - *.md"):

        if "Daily Research Briefing" in file_path.name:

            continue



        content = file_path.read_text(encoding="utf-8")





        if "## AI Analysis" in content:

            analysis = content.split("## AI Analysis", 1)[1]

        elif "## Streszczenie AI" in content:

            analysis = content.split("## Streszczenie AI", 1)[1]

        else:

            continue



        for transcript_heading in ("## Transcript", "## Transkrypt"):

            if transcript_heading in analysis:

                analysis = analysis.split(transcript_heading, 1)[0]



        analysis = analysis.strip()





        if analysis:

                notes.append(f"## {file_path.stem}\n\n{analysis}")



    if not notes:

        print("No research analyses found for today.")

        return



    briefing = (

        f"# Daily Research Briefing — {today}\n\n"

        f"Materials analyzed: {len(notes)}\n\n"

        + "\n\n---\n\n".join(notes)

    )



    briefing_path.write_text(briefing, encoding="utf-8")

    print(f"Daily briefing saved: {briefing_path}")



def build_cross_source_prompt(analyses):

    """Prepare independent source analyses for cross-source synthesis."""



    sources = []



    for article in analyses:

        sources.append(

            f"SOURCE ID: {article['source_id']}\n"

            f"TITLE: {article['title']}\n"

            f"URL: {article['url']}\n"

            f"ANALYSIS:\n{article['analysis']}"

        )



    source_materials = "\n\n--- SEPARATE SOURCE ---\n\n".join(sources)



    return fr"""

You are a research synthesis agent.



Analyze the following sources independently before comparing them.



RULES:

\- Never merge claims without preserving their source attribution.

\- Distinguish evidence, opinion, and your own interpretation.

\- Identify agreements, contradictions, and genuinely new connections.

\- Do not claim consensus based on a single source.

\- Cite source IDs and titles for every important finding.

\- If evidence is insufficient, say so explicitly.



OUTPUT:

1\. Recurring signals, with source IDs

2\. Contradictions and disagreements, with source IDs

3\. New connections and hypotheses, clearly labelled as hypotheses

4\. Strategic implications for AI agents and organizational transformation

5\. Open questions and experiments worth exploring



SOURCES:

{source_materials}

"""



def load_analyses_for_synthesis():

    """Load existing source analyses from Obsidian."""

    from pathlib import Path



    research_folder = Path("Research-Agent/03 Research")

    analyses = []



    if not research_folder.exists():

        print(f"Research folder not found: {research_folder}")

        return analyses



    for file_path in research_folder.glob("*.md"):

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



        for heading in ("## Transcript", "## Transkrypt", "## Transkrypt"):

            if heading in analysis:

                analysis = analysis.split(heading, 1)[0]



        analysis = analysis.strip()



        if not analysis:

            continue



        analyses.append({

            "source_id": metadata.get("source_id", file_path.stem),

            "title": metadata.get("title", file_path.stem),

            "url": metadata.get("url", ""),

            "analysis": analysis,

        })



    print(f"Loaded {len(analyses)} source analyses.")

    return analyses



def run_cross_source_synthesis():

    """Create a cross-source synthesis report in Obsidian."""



    analyses = load_analyses_for_synthesis()



    if len(analyses) < 2:

        print("At least two source analyses are needed for synthesis.")

        return



    prompt = build_cross_source_prompt(analyses)

    synthesis = call_ai(prompt)



    if not synthesis:

        print("Cross-source synthesis failed.")

        return



    from pathlib import Path

    from datetime import datetime



    today = datetime.now().strftime("%Y-%m-%d")

    output_path = Path("Research-Agent/03 Research") / (

        f"{today} - Cross-Source Synthesis.md"

    )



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

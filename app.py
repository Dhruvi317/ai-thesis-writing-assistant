
from flask import Flask, render_template, request
import json
import os
import re
import pandas as pd

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
TEMPLATE_FILE = os.path.join(DATA_DIR, "templates.json")

os.makedirs(DATA_DIR, exist_ok=True)

DEFAULT_TEMPLATES = {
    "chapters": [
        "Introduction",
        "Literature Review",
        "Research Methodology",
        "Results and Discussion",
        "Conclusion and Future Work"
    ],
    "citations": {
        "APA": "{author} ({year}). {title}. {publisher}.",
        "IEEE": '[1] {author}, "{title}," {publisher}, {year}.'
    }
}

if not os.path.exists(TEMPLATE_FILE):
    with open(TEMPLATE_FILE, "w", encoding="utf-8") as file:
        json.dump(DEFAULT_TEMPLATES, file, indent=4)


def load_templates():
    with open(TEMPLATE_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def generate_outline(title, topic, chapters):
    lines = [
        f"THESIS TITLE: {title}",
        f"RESEARCH TOPIC: {topic}",
        "",
        "PROPOSED THESIS STRUCTURE",
        ""
    ]

    for number, chapter in enumerate(chapters, start=1):
        lines.append(f"Chapter {number}: {chapter}")
        lines.append(f"  1.1 Overview of {topic}")
        lines.append("  1.2 Objectives and scope")
        lines.append("  1.3 Summary of the chapter")
        lines.append("")

    return "\n".join(lines)


def generate_abstract(topic, objective, method):
    return (
        f"This proposed research focuses on {topic}. "
        f"The primary objective is to {objective}. "
        f"The planned research approach involves {method}. "
        "The findings will be analyzed to address the research "
        "objectives and identify potential implications. "
        "This abstract is a draft and should be revised after "
        "the research and analysis are completed."
    )


def create_citation(author, year, title, publisher, style):
    templates = load_templates()["citations"]
    citation_template = templates.get(style, templates["APA"])

    return citation_template.format(
        author=author,
        year=year,
        title=title,
        publisher=publisher
    )


def improve_academic_language(text):
    replacements = {
        r"\ba lot of\b": "a substantial amount of",
        r"\bshows\b": "demonstrates",
        r"\bgets\b": "obtains",
        r"\bfind out\b": "determine",
        r"\buse\b": "utilize",
        r"\bbig\b": "significant",
        r"\bvery good\b": "highly effective"
    }

    improved = text.strip()

    for pattern, replacement in replacements.items():
        improved = re.sub(
            pattern, replacement, improved,
            flags=re.IGNORECASE
        )

    return improved


def analyze_text(text):
    words = re.findall(r"\b[\w'-]+\b", text)
    sentences = [
        sentence for sentence in re.split(r"[.!?]+", text)
        if sentence.strip()
    ]

    word_count = len(words)
    sentence_count = len(sentences)

    return {
        "word_count": word_count,
        "sentence_count": sentence_count,
        "average_sentence_length": round(
            word_count / sentence_count, 2
        ) if sentence_count else 0
    }


@app.route("/", methods=["GET", "POST"])
def index():
    result = ""
    stats = None
    message = ""
    action = "outline"

    title = ""
    topic = ""
    objective = ""
    method = ""
    source_text = ""
    author = ""
    year = ""
    publisher = ""
    citation_style = "APA"

    chapters = load_templates()["chapters"]

    if request.method == "POST":
        action = request.form.get("action", "outline")
        title = request.form.get("title", "").strip()
        topic = request.form.get("topic", "").strip()
        objective = request.form.get("objective", "").strip()
        method = request.form.get("method", "").strip()
        source_text = request.form.get("source_text", "").strip()
        author = request.form.get("author", "").strip()
        year = request.form.get("year", "").strip()
        publisher = request.form.get("publisher", "").strip()
        citation_style = request.form.get("citation_style", "APA")

        if action == "outline":
            if not title or not topic:
                message = "Enter both a thesis title and research topic."
            else:
                result = generate_outline(title, topic, chapters)

        elif action == "abstract":
            if not topic or not objective or not method:
                message = "Complete the topic, objective, and method fields."
            else:
                result = generate_abstract(topic, objective, method)

        elif action == "citation":
            if not all([author, year, title, publisher]):
                message = "Complete all four reference fields."
            elif not year.isdigit():
                message = "Enter the publication year as a number."
            else:
                result = create_citation(
                    author, year, title, publisher, citation_style
                )
                message = (
                    "Check the citation against the official source "
                    "and the required citation style."
                )

        elif action == "improve":
            if not source_text:
                message = "Enter text to improve."
            else:
                result = improve_academic_language(source_text)
                stats = analyze_text(source_text)

        elif action == "analyze":
            if not source_text:
                message = "Enter text to analyze."
            else:
                stats = analyze_text(source_text)
                result = "Text analysis completed."

    return render_template(
        "index.html",
        result=result,
        stats=stats,
        message=message,
        action=action,
        title=title,
        topic=topic,
        objective=objective,
        method=method,
        source_text=source_text,
        author=author,
        year=year,
        publisher=publisher,
        citation_style=citation_style
    )

@app.route("/debug-check")
def debug_check():
    from flask import Response

    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Flask Diagnostic</title>
    </head>
    <body style="font-family: Arial; padding: 40px;">
        <h1 style="color: purple;">
            Flask is working!
        </h1>
        <p>If you can see this, Flask can display HTML.</p>
    </body>
    </html>
    """

    return Response(html, mimetype="text/html")
if __name__ == "__main__":
    app.run(debug=True)

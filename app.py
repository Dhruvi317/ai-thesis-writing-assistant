import json
import os
import re
from collections import Counter

import nltk
from flask import Flask, render_template, request
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from werkzeug.utils import secure_filename
from pypdf import PdfReader
from docx import Document
from transformers import pipeline

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
TEMPLATE_FILE = os.path.join(DATA_DIR, "templates.json")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
ALLOWED_EXTENSIONS = {"pdf", "docx"}

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB upload limit

DEFAULT_TEMPLATES = {
    "chapters": [
        "Introduction",
        "Literature Review",
        "Research Methodology",
        "Results and Discussion",
        "Conclusion and Future Work",
    ],
    "citations": {
        "APA": "{author} ({year}). {title}. {publisher}.",
        "IEEE": '[1] {author}, "{title}," {publisher}, {year}.',
    },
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
        "",
    ]

    for number, chapter in enumerate(chapters, start=1):
        lines.append(f"Chapter {number}: {chapter}")
        lines.append(f"  {number}.1 Overview of {topic}")
        lines.append(f"  {number}.2 Objectives and scope")
        lines.append(f"  {number}.3 Summary of the chapter")
        lines.append("")

    return "\n".join(lines)


_ai_generator = None


def get_ai_generator():
    """Load the text-generation model only when it is first needed."""
    global _ai_generator
    if _ai_generator is None:
        _ai_generator = pipeline(
            "text2text-generation",
            model="google/flan-t5-small",
        )
    return _ai_generator


def generate_chapter_content(topic, chapter, key_points):
    """Generate a chapter draft using the configured language model."""
    if not topic.strip() or not chapter.strip():
        return "Please enter a research topic and select a chapter."

    prompt = (
        "Write a structured academic thesis chapter draft. "
        "Do not invent research findings, statistics, or citations. "
        "If evidence is missing, say that it needs to be supplied by the researcher. "
        f"Research topic: {topic}. "
        f"Chapter: {chapter}. "
        f"Key points: {key_points or 'General outline'}. "
        "Include an introduction, discussion, and conclusion."
    )

    try:
        generator = get_ai_generator()
        output = generator(
            prompt,
            max_new_tokens=200,
            do_sample=True,
            temperature=0.7,
            truncation=True,
        )
        return output[0]["generated_text"]
    except Exception as exc:
        app.logger.exception("AI generation error: %s", exc)
        return "AI generation failed. Check the VS Code terminal for details."


def generate_abstract(topic, objective, method):
    return (
        f"This proposed research focuses on {topic}. "
        f"The primary objective is to {objective}. "
        f"The planned research approach involves {method}. "
        "The findings will be analyzed to address the research objectives "
        "and identify potential implications. This abstract is a draft and "
        "should be revised after the research and analysis are completed."
    )


def create_citation(author, year, title, publisher, style):
    templates = load_templates()["citations"]
    citation_template = templates.get(style, templates["APA"])
    return citation_template.format(
        author=author,
        year=year,
        title=title,
        publisher=publisher,
    )


def improve_academic_language(text):
    replacements = {
        r"\ba lot of\b": "a substantial amount of",
        r"\bshows\b": "demonstrates",
        r"\bgets\b": "obtains",
        r"\bfind out\b": "determine",
        r"\buse\b": "utilize",
        r"\bbig\b": "significant",
        r"\bvery good\b": "highly effective",
    }

    improved = text.strip()
    for pattern, replacement in replacements.items():
        improved = re.sub(
            pattern,
            replacement,
            improved,
            flags=re.IGNORECASE,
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
        ) if sentence_count else 0,
    }


def analyze_text_nlp(text):
    """Analyze academic text using NLTK."""
    if not text.strip():
        return {"error": "Please enter text for analysis."}

    try:
        words = word_tokenize(text.lower())
        english_stopwords = set(stopwords.words("english"))
        meaningful_words = [
            word for word in words
            if word.isalpha() and word not in english_stopwords
        ]

        return {
            "word_count": sum(1 for word in words if word.isalpha()),
            "meaningful_word_count": len(meaningful_words),
            "most_common_words": Counter(meaningful_words).most_common(5),
        }
    except LookupError:
        return {
            "error": (
                "NLTK resources are missing. In the VS Code terminal, run "
                "python -c \"import nltk; nltk.download('punkt'); "
                "nltk.download('punkt_tab'); nltk.download('stopwords')\" "
                "and restart the app."
            )
        }


def extract_document_text(file_path, extension):
    """Extract text from an uploaded PDF or DOCX research document."""
    if extension == "pdf":
        reader = PdfReader(file_path)
        extracted = "\n".join(
            page.extract_text() or "" for page in reader.pages
        )
    elif extension == "docx":
        document = Document(file_path)
        extracted = "\n".join(
            paragraph.text for paragraph in document.paragraphs
        )
    else:
        return ""

    return extracted.strip()


def generate_literature_review_summary(extracted_text):
    """Create a lightweight extractive summary without downloading an AI model."""
    import re

    text = re.sub(r"\s+", " ", extracted_text).strip()

    if not text:
        return "No readable text was found in the document."

    sentences = re.split(r"(?<=[.!?])\s+", text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 25]

    if not sentences:
        return text[:1500]

    # Select sentences from across the paper, preserving their original order.
    count = min(8, len(sentences))
    if len(sentences) <= count:
        selected = sentences
    else:
        indices = [
            round(i * (len(sentences) - 1) / (count - 1))
            for i in range(count)
        ]
        selected = [sentences[i] for i in indices]

    return (
        "LITERATURE REVIEW SUMMARY\n\n"
        "Note: This is an extractive summary, not an AI-generated analysis.\n\n"
        + "\n".join(f"• {sentence}" for sentence in selected)
    )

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

        if action == "literature_review":
            uploaded_file = request.files.get("research_file")

            if not uploaded_file or not uploaded_file.filename:
                message = "Please upload a research paper."
            else:
                filename = secure_filename(uploaded_file.filename)
                extension = (
                    filename.rsplit(".", 1)[-1].lower()
                    if "." in filename else ""
                )

                if extension not in ALLOWED_EXTENSIONS:
                    message = "Only PDF and DOCX files are supported."
                else:
                    file_path = os.path.join(
                        app.config["UPLOAD_FOLDER"], filename
                    )
                    try:
                        uploaded_file.save(file_path)
                        extracted_text = extract_document_text(
                            file_path, extension
                        )

                        if extracted_text:
                            result = generate_literature_review_summary(
                                extracted_text
                            )
                        else:
                            message = (
                                "No readable text found. If this is a scanned "
                                "PDF, it may need OCR before it can be analyzed."
                            )
                    except Exception as exc:
                        app.logger.exception("Literature review error: %s", exc)
                        message = (
                            "Could not read this document. Try another text-based "
                            "PDF or DOCX file."
                        )
                    finally:
                        if os.path.exists(file_path):
                            try:
                                os.remove(file_path)
                            except OSError:
                                app.logger.warning(
                                    "Could not remove temporary upload: %s",
                                    file_path,
                                )

        elif action == "outline":
            if not title or not topic:
                message = "Enter both a thesis title and research topic."
            else:
                result = generate_outline(title, topic, chapters)

        elif action == "abstract":
            if not topic or not objective or not method:
                message = "Complete the topic, objective, and method fields."
            else:
                result = generate_abstract(topic, objective, method)

        elif action == "chapter":
            chapter = request.form.get("chapter", "").strip()
            key_points = request.form.get("key_points", "").strip()

            if not topic or not chapter:
                message = "Enter a research topic and select a chapter."
            else:
                result = generate_chapter_content(
                    topic, chapter, key_points
                )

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
                stats = analyze_text_nlp(source_text)
                if "error" in stats:
                    message = stats["error"]
                    result = ""
                else:
                    result = (
                        "NLP Text Analysis Completed!\n\n"
                        f"Total words: {stats['word_count']}\n"
                        f"Meaningful words: {stats['meaningful_word_count']}\n"
                        f"Most common words: {stats['most_common_words']}"
                    )

        else:
            message = "Unknown action. Please select a valid feature."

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
        citation_style=citation_style,
        chapters=chapters,
    )


@app.route("/debug-check")
def debug_check():
    from flask import Response

    html = """
    <!DOCTYPE html>
    <html>
    <head><title>Flask Diagnostic</title></head>
    <body style="font-family: Arial; padding: 40px;">
        <h1 style="color: purple;">Flask is working!</h1>
        <p>If you can see this, Flask can display HTML.</p>
    </body>
    </html>
    """
    return Response(html, mimetype="text/html")


@app.errorhandler(413)
def file_too_large(_error):
    return (
        "The uploaded file is too large. Please upload a file smaller than 10 MB.",
        413,
    )


if __name__ == "__main__":
    app.run(debug=True)

"""AstraAI Flask application.

This single-file backend is intentionally beginner-friendly for academic review
while still including validation, safe JSON persistence, API error handling,
and a dependable offline AI fallback.
"""

from __future__ import annotations

import json
import os
import random
import re
import threading
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, render_template, request

try:
    from openai import OpenAI
except ImportError:  # The fallback engine still works if OpenAI is not installed.
    OpenAI = None


BASE_DIR = Path(__file__).resolve().parent
FEEDBACK_FILE = BASE_DIR / "feedback.json"
HISTORY_FILE = BASE_DIR / "history.json"
MAX_PROMPT_LENGTH = 12_000
MAX_HISTORY_ITEMS = 50
VALID_MODES = {"question", "summary", "creative"}
VALID_SUMMARY_STYLES = {"short", "bullets", "eli5"}
VALID_CREATIVE_TYPES = {"story", "poem", "essay", "caption", "blog"}

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False

# A lock avoids overlapping writes when multiple requests arrive together.
storage_lock = threading.Lock()


SYSTEM_PROMPTS = {
    "question": [
        (
            "Formal educational assistant",
            "You are a formal educational assistant. Give accurate, structured, "
            "academically appropriate answers. Define important terms and avoid "
            "unsupported claims.",
        ),
        (
            "Beginner-friendly explainer",
            "You are a patient tutor. Explain the answer in simple language, use "
            "a helpful example where useful, and avoid unnecessary jargon.",
        ),
        (
            "Detailed analytical response",
            "You are an analytical research assistant. Answer directly, examine "
            "the topic step by step, and include relevant context and limitations.",
        ),
    ],
    "summary": [
        (
            "Concise summary",
            "Summarize the supplied text into one compact paragraph. Preserve the "
            "central meaning, key facts, and conclusion without adding new claims.",
        ),
        (
            "Bullet key points",
            "Summarize the supplied text as clear bullet points. Prioritize the "
            "most important facts, decisions, and outcomes.",
        ),
        (
            "ELI5 simplified summary",
            "Explain the supplied text as if teaching a curious beginner. Use "
            "simple words while preserving the original meaning.",
        ),
    ],
    "creative": [
        (
            "Imaginative storyteller",
            "You are a highly imaginative storyteller. Create vivid, original "
            "writing with sensory details, a strong voice, and a satisfying arc.",
        ),
        (
            "Professional writer",
            "You are a polished professional writer. Produce coherent, purposeful "
            "content with excellent structure, tone, grammar, and flow.",
        ),
        (
            "Social-media creator",
            "You are an engaging social-media creator. Write energetic, memorable "
            "content with a strong hook and concise, audience-friendly language.",
        ),
    ],
}


KNOWLEDGE_BASE = {
    "artificial intelligence": (
        "Artificial intelligence (AI) is the field of building computer systems "
        "that can perform tasks associated with human intelligence, such as "
        "learning, reasoning, language understanding, and pattern recognition."
    ),
    "prompt engineering": (
        "Prompt engineering is the practice of designing and refining instructions "
        "given to an AI model so it produces more accurate, relevant, and "
        "well-structured results. It commonly specifies a role, task, context, "
        "constraints, and desired output format."
    ),
    "machine learning": (
        "Machine learning is a branch of AI in which algorithms learn patterns "
        "from data to make predictions or decisions without being explicitly "
        "programmed for every case."
    ),
    "flask": (
        "Flask is a lightweight Python web framework. It maps URLs to Python "
        "functions, renders HTML templates, and makes it straightforward to build "
        "web applications and JSON APIs."
    ),
    "python": (
        "Python is a high-level programming language known for readable syntax "
        "and a large ecosystem. It is widely used in web development, automation, "
        "data science, and artificial intelligence."
    ),
    "api": (
        "An API, or Application Programming Interface, is a defined way for "
        "software systems to exchange requests and responses."
    ),
    "large language model": (
        "A large language model (LLM) is an AI model trained on extensive text data "
        "to recognize language patterns and generate or transform text."
    ),
}


def utc_timestamp() -> str:
    """Return an ISO 8601 timestamp suitable for JSON storage."""

    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _read_json(path: Path) -> list[dict[str, Any]]:
    """Read a JSON list and recover gracefully from missing/corrupt files."""

    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def _write_json(path: Path, data: list[dict[str, Any]]) -> None:
    """Save a JSON list using UTF-8 text."""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def load_feedback() -> list[dict[str, Any]]:
    """Load all saved feedback entries."""

    with storage_lock:
        return _read_json(FEEDBACK_FILE)


def save_feedback(entry: dict[str, Any]) -> None:
    """Append one feedback entry to feedback.json."""

    with storage_lock:
        feedback = _read_json(FEEDBACK_FILE)
        feedback.append(entry)
        _write_json(FEEDBACK_FILE, feedback)


def save_history(entry: dict[str, Any]) -> None:
    """Store newest history first and keep the file at a practical size."""

    with storage_lock:
        history = _read_json(HISTORY_FILE)
        history.insert(0, entry)
        _write_json(HISTORY_FILE, history[:MAX_HISTORY_ITEMS])


def _split_sentences(text: str) -> list[str]:
    """Split prose into usable sentences without external NLP dependencies."""

    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []
    return [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+", cleaned)
        if sentence.strip()
    ]


def summarize_text(text: str, style: str = "short") -> str:
    """Create an extractive summary by ranking informative sentences."""

    sentences = _split_sentences(text)
    if not sentences:
        return "I could not find enough text to summarize."
    if len(sentences) <= 2:
        selected = sentences
    else:
        stop_words = {
            "a", "an", "and", "are", "as", "at", "be", "been", "but", "by",
            "for", "from", "has", "have", "he", "her", "in", "is", "it", "its",
            "of", "on", "or", "that", "the", "their", "they", "this", "to", "was",
            "were", "will", "with", "you",
        }
        words = re.findall(r"[a-zA-Z]{3,}", text.lower())
        frequencies = Counter(word for word in words if word not in stop_words)
        scores = []
        for index, sentence in enumerate(sentences):
            sentence_words = re.findall(r"[a-zA-Z]{3,}", sentence.lower())
            score = sum(frequencies[word] for word in sentence_words)
            score = score / max(len(sentence_words), 1)
            # The opening and closing sentences often contain useful framing.
            if index in {0, len(sentences) - 1}:
                score *= 1.12
            scores.append((score, index, sentence))

        target_count = min(max(2, round(len(sentences) * 0.32)), 5)
        best = sorted(scores, reverse=True)[:target_count]
        selected = [item[2] for item in sorted(best, key=lambda item: item[1])]

    if style == "bullets":
        return "\n".join(f"• {sentence}" for sentence in selected)
    if style == "eli5":
        simplified = " ".join(selected)
        replacements = {
            "utilize": "use",
            "approximately": "about",
            "demonstrate": "show",
            "numerous": "many",
            "individuals": "people",
            "therefore": "so",
            "however": "but",
        }
        for complex_word, simple_word in replacements.items():
            simplified = re.sub(
                rf"\b{complex_word}\b", simple_word, simplified, flags=re.IGNORECASE
            )
        return f"Here is the simple version:\n\n{simplified}"
    return " ".join(selected)


def creative_generation(prompt: str, content_type: str = "story") -> str:
    """Generate polished template-based creative content for offline demos."""

    topic = prompt.strip().rstrip(".!?")
    if content_type == "poem":
        return (
            f"**Signals of {topic.title()}**\n\n"
            f"Beneath the quiet glow of night,\n"
            f"{topic} wakes in threads of light.\n"
            "A question turns, a bright idea,\n"
            "And distant possibilities draw near.\n\n"
            "We shape the words, the patterns start,\n"
            "Where careful logic meets the heart.\n"
            "Tomorrow hums beyond our view -\n"
            "A world made bold by what we do."
        )
    if content_type == "essay":
        return (
            f"**The Importance of {topic.title()}**\n\n"
            f"{topic.title()} has become an important subject because it connects "
            "today's choices with tomorrow's possibilities. Understanding it "
            "requires more than memorizing facts; it requires examining its "
            "purpose, impact, and practical value.\n\n"
            f"One major strength of {topic} is its ability to inspire improvement. "
            "When people approach the subject thoughtfully, they can identify "
            "problems, compare solutions, and make informed decisions. At the same "
            "time, responsible use is essential so that progress remains fair, "
            "safe, and beneficial.\n\n"
            f"In conclusion, {topic} deserves attention not only as an idea but as "
            "a tool for meaningful change. With knowledge, creativity, and ethical "
            "judgment, its potential can be directed toward a better future."
        )
    if content_type == "caption":
        return (
            f"Turning curiosity into possibility with {topic}. ✨\n\n"
            "Small prompts. Bold ideas. A smarter tomorrow.\n\n"
            "#Innovation #Creativity #FutureReady #AstraAI"
        )
    if content_type == "blog":
        return (
            f"**Why {topic.title()} Matters More Than Ever**\n\n"
            f"What if {topic} could change the way we learn, create, and solve "
            "everyday problems? That possibility is no longer distant. As new "
            "ideas move from experiments into real life, understanding the subject "
            "has become valuable for students, professionals, and curious minds "
            "alike. In this article, we will explore what makes it powerful, where "
            "it creates value, and how to approach it responsibly."
        )

    return (
        f"**The Last Signal**\n\n"
        f"At 2:17 in the morning, the city screens began displaying the same two "
        f"words: *{topic.title()}*.\n\n"
        "Mira was the only person awake in the university lab. She leaned toward "
        "the monitor as a pale violet map unfolded across it, revealing a path "
        "that did not exist on any campus plan. Curiosity defeated caution. She "
        "followed the glowing route through silent corridors to a forgotten room "
        "beneath the library.\n\n"
        "Inside, an old machine waited beneath a layer of dust. When Mira spoke "
        "the mysterious words, it answered with a question: \"What future would "
        "you build if you knew your first attempt could fail?\"\n\n"
        "She smiled and placed her hand on the console. \"A future brave enough to "
        "try again.\"\n\n"
        "The machine lit up. Above the sleeping city, every screen changed once "
        "more: *Begin.*"
    )


def _fallback_question(prompt: str) -> str:
    """Answer known topics and provide a transparent general response otherwise."""

    normalized = prompt.lower()
    for topic, answer in KNOWLEDGE_BASE.items():
        if topic in normalized:
            return f"{answer}\n\n**In simple terms:** It helps people understand and solve problems more effectively."

    if re.search(r"\b(hello|hi|hey)\b", normalized):
        return (
            "Hello! I am AstraAI. Ask me about AI, prompt engineering, Python, "
            "Flask, machine learning, APIs, or use the other modes to summarize "
            "and create content."
        )
    if "who are you" in normalized or "what are you" in normalized:
        return (
            "I am AstraAI, a prompt-engineering assistant built with Flask. I can "
            "answer questions, summarize text, and generate creative content. I "
            "also include an offline fallback engine, so the demo works without an API key."
        )
    return (
        "I am currently using AstraAI's offline knowledge engine, and this topic "
        "is outside its compact built-in knowledge base.\n\n"
        f"**Your question:** {prompt}\n\n"
        "For the strongest factual answer, add an `OPENAI_API_KEY` to enable the "
        "cloud AI model. You can still try questions about AI, prompt engineering, "
        "machine learning, Python, Flask, APIs, or large language models."
    )


def fallback_response(
    prompt: str,
    mode: str,
    summary_style: str = "short",
    creative_type: str = "story",
) -> str:
    """Route the request to the correct offline generation function."""

    if mode == "summary":
        return summarize_text(prompt, summary_style)
    if mode == "creative":
        return creative_generation(prompt, creative_type)
    return _fallback_question(prompt)


def _select_prompt(
    mode: str, summary_style: str, creative_type: str
) -> tuple[str, str]:
    """Intelligently choose one of the three engineered prompts per mode."""

    if mode == "summary":
        style_index = {"short": 0, "bullets": 1, "eli5": 2}[summary_style]
        return SYSTEM_PROMPTS[mode][style_index]
    if mode == "creative":
        style_index = 2 if creative_type == "caption" else random.choice([0, 1])
        return SYSTEM_PROMPTS[mode][style_index]
    return random.choice(SYSTEM_PROMPTS[mode])


def generate_response(
    prompt: str,
    mode: str,
    summary_style: str = "short",
    creative_type: str = "story",
) -> tuple[str, str, str]:
    """Generate through OpenAI when configured, otherwise use the fallback."""

    style_name, system_prompt = _select_prompt(mode, summary_style, creative_type)
    api_key = os.getenv("OPENAI_API_KEY", "").strip()

    if api_key and OpenAI is not None:
        try:
            client = OpenAI(api_key=api_key)
            extra_instruction = ""
            if mode == "creative":
                extra_instruction = f"\nCreate a {creative_type}."
            response = client.responses.create(
                model=os.getenv("OPENAI_MODEL", "gpt-5-mini"),
                instructions=system_prompt + extra_instruction,
                input=prompt,
                max_output_tokens=900,
            )
            if response.output_text.strip():
                return response.output_text.strip(), style_name, "OpenAI API"
        except Exception as error:
            # A cloud failure never breaks the classroom demonstration.
            app.logger.warning("OpenAI request failed; using fallback: %s", error)

    answer = fallback_response(prompt, mode, summary_style, creative_type)
    return answer, style_name, "Offline fallback"


def _json_error(message: str, status_code: int):
    """Create consistent JSON validation/error responses."""

    return jsonify({"success": False, "error": message}), status_code


@app.get("/")
def index():
    """Render the AstraAI interface."""

    return render_template("index.html")


@app.post("/ask")
def ask():
    """Validate a request, generate an answer, and save prompt history."""

    data = request.get_json(silent=True) or {}
    prompt = str(data.get("prompt", "")).strip()
    mode = str(data.get("mode", "")).strip().lower()
    summary_style = str(data.get("summary_style", "short")).strip().lower()
    creative_type = str(data.get("creative_type", "story")).strip().lower()

    if not prompt:
        return _json_error("Please enter a prompt before generating.", 400)
    if len(prompt) > MAX_PROMPT_LENGTH:
        return _json_error(
            f"Your prompt is too long. Please keep it under {MAX_PROMPT_LENGTH:,} characters.",
            413,
        )
    if mode not in VALID_MODES:
        return _json_error("Invalid assistant mode selected.", 400)
    if summary_style not in VALID_SUMMARY_STYLES:
        return _json_error("Invalid summary style selected.", 400)
    if creative_type not in VALID_CREATIVE_TYPES:
        return _json_error("Invalid creative content type selected.", 400)

    try:
        response_text, prompt_style, engine = generate_response(
            prompt, mode, summary_style, creative_type
        )
        entry = {
            "id": f"{int(datetime.now(timezone.utc).timestamp() * 1000)}",
            "timestamp": utc_timestamp(),
            "prompt": prompt,
            "mode": mode,
            "prompt_style": prompt_style,
        }
        save_history(entry)
        return jsonify(
            {
                "success": True,
                "response": response_text,
                "history_item": entry,
                "prompt_style": prompt_style,
                "engine": engine,
            }
        )
    except Exception as error:
        app.logger.exception("Unexpected response generation error: %s", error)
        return _json_error("A server error occurred. Please try again.", 500)


@app.post("/feedback")
def feedback():
    """Save helpful/not-helpful feedback for the latest answer."""

    data = request.get_json(silent=True) or {}
    rating = str(data.get("feedback", "")).strip().lower()
    prompt = str(data.get("prompt", "")).strip()
    mode = str(data.get("mode", "")).strip().lower()

    if rating not in {"helpful", "not_helpful"}:
        return _json_error("Feedback must be helpful or not helpful.", 400)
    if not prompt or mode not in VALID_MODES:
        return _json_error("Feedback is missing valid response information.", 400)

    save_feedback(
        {
            "timestamp": utc_timestamp(),
            "prompt": prompt[:MAX_PROMPT_LENGTH],
            "mode": mode,
            "feedback": rating,
        }
    )
    return jsonify({"success": True, "message": "Thank you for your feedback!"})


@app.get("/history")
def history():
    """Return saved prompts for the history sidebar."""

    with storage_lock:
        items = _read_json(HISTORY_FILE)
    return jsonify({"success": True, "history": items[:MAX_HISTORY_ITEMS]})


@app.errorhandler(404)
def not_found(_error):
    """Return JSON for unknown API paths and the app for browser navigation."""

    if request.path.startswith(("/ask", "/feedback", "/history")):
        return _json_error("The requested endpoint was not found.", 404)
    return render_template("index.html"), 404


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "0") == "1",
    )

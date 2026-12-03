import os
import json
from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required
from app import csrf
from app.help_kb import KB, search_kb

help_bp = Blueprint("help", __name__, url_prefix="/help")

ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
# A light, inexpensive model - only used if the guesthouse owner chooses to
# add an API key. Nothing in this app requires it.
ANTHROPIC_MODEL = "claude-haiku-5-5"


@help_bp.route("/")
@login_required
def help_home():
    topics = [{"id": e["id"], "title": e["title"]} for e in KB]
    return render_template("help.html", topics=topics)


@help_bp.route("/ask", methods=["POST"])
@csrf.exempt  # this endpoint only answers questions - it changes nothing in the system
@login_required
def ask():
    question = (request.get_json(silent=True) or {}).get("question", "").strip()
    if not question:
        return jsonify({"answer": "Type a question first - for example, \"how do I check out a guest?\"", "source": "none"})

    matches = search_kb(question, top_n=3)

    if not matches:
        return jsonify({
            "answer": (
                "I couldn't find anything in the guide that matches that. Try asking about a specific "
                "task, like \"how do I check in a guest\" or \"how do I close my shift\" - or pick a topic "
                "from the list below."
            ),
            "source": "none",
        })

    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if api_key:
        ai_answer = _ask_claude(question, matches, api_key)
        if ai_answer:
            return jsonify({"answer": ai_answer, "source": "ai"})

    # No API key configured, or the API call failed - fall back to the
    # best direct match from the built-in guide. This always works, with
    # no internet connection required.
    best = matches[0]
    return jsonify({"answer": best["answer"], "source": "guide", "title": best["title"]})


def _ask_claude(question, matches, api_key):
    """Optional: ask Claude to phrase a friendlier answer, grounded only in
    the matched how-to guides below. Returns None on any failure so the
    caller can fall back to the plain guide answer - this must never crash
    the app just because the internet is down.
    """
    try:
        import requests
    except ImportError:
        return None

    context = "\n\n".join(f"### {m['title']}\n{m['answer']}" for m in matches)
    system_prompt = (
        "You are a helpful assistant inside a guesthouse management system, teaching staff how to use "
        "it. Answer ONLY using the how-to guides provided below - do not invent features that aren't "
        "described there. Keep answers short and in plain, step-by-step language for non-technical "
        "hotel staff. If the guides don't actually cover what was asked, say so plainly.\n\n"
        f"{context}"
    )

    try:
        response = requests.post(
            ANTHROPIC_API_URL,
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            data=json.dumps({
                "model": ANTHROPIC_MODEL,
                "max_tokens": 400,
                "system": system_prompt,
                "messages": [{"role": "user", "content": question}],
            }),
            timeout=8,
        )
        response.raise_for_status()
        data = response.json()
        parts = [block["text"] for block in data.get("content", []) if block.get("type") == "text"]
        text = "\n".join(parts).strip()
        return text or None
    except Exception:
        return None

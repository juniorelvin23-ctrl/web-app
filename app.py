from flask import Flask, jsonify, render_template, request, redirect, url_for
import os
import requests
import uuid

app = Flask(__name__)

# In-memory starter store (swap for SQLite/Postgres when you want persistence across restarts)
VAULT = {
    "demo": {
        "id": "demo",
        "title": "Client Scope / Study Card",
        "tag": "READY",
        "body": "Deliverable: Responsive landing page + /health endpoint + automated deploy checks.",
    }
}


def polish_with_groq(text: str, mode: str = "summarize") -> str:
    api_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not api_key:
        return text.strip()

    prompt = (
        "Summarize this into crisp, high-signal bullet points:"
        if mode == "summarize"
        else "Rewrite this into a sharp, executive, client-ready brief:"
    )
    try:
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": "llama-3.3-70b-versatile",
                "messages": [
                    {"role": "system", "content": "Be concise, structured, and practical."},
                    {"role": "user", "content": f"{prompt}\n\n{text}"},
                ],
                "temperature": 0.3,
            },
            timeout=15,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        return text.strip()


@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        title = (request.form.get("title") or "Untitled Card").strip()[:80]
        tag = (request.form.get("tag") or "NOTE").strip().upper()[:16]
        body = (request.form.get("body") or "").strip()
        action = request.form.get("action", "save")

        if body:
            if action in ("summarize", "executive"):
                body = polish_with_groq(body, mode=action)
            card_id = uuid.uuid4().hex[:6]
            VAULT[card_id] = {"id": card_id, "title": title, "tag": tag, "body": body}
            return redirect(url_for("view_card", card_id=card_id))

    cards = list(reversed(list(VAULT.values())))
    ai_enabled = bool(os.environ.get("GROQ_API_KEY", "").strip())
    return render_template("index.html", cards=cards, active_card=None, ai_enabled=ai_enabled)


@app.route("/c/<card_id>")
def view_card(card_id):
    card = VAULT.get(card_id)
    if not card:
        return redirect(url_for("home"))
    cards = list(reversed(list(VAULT.values())))
    ai_enabled = bool(os.environ.get("GROQ_API_KEY", "").strip())
    return render_template("index.html", cards=cards, active_card=card, ai_enabled=ai_enabled)


@app.route("/api/cards", methods=["GET", "POST"])
def api_cards():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        body = (data.get("body") or "").strip()
        if not body:
            return jsonify(error="body is required"), 400
        card_id = uuid.uuid4().hex[:6]
        card = {
            "id": card_id,
            "title": (data.get("title") or "API Card").strip()[:80],
            "tag": (data.get("tag") or "API").strip().upper()[:16],
            "body": body,
        }
        VAULT[card_id] = card
        return jsonify(card), 201
    return jsonify(cards=list(VAULT.values()))


@app.route("/health")
def health():
    return jsonify(status="ok", service="web-app", cards=len(VAULT)), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

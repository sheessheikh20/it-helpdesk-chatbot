# app.py — Flask web server for the IT Helpdesk chatbot
# Run with: python app.py

from flask import Flask, jsonify, render_template, request
from chatbot import load_knowledge_base, get_response, get_suggested_questions

app = Flask(__name__)
kb = load_knowledge_base()

TOPICS = [
    "Wi-Fi & Internet",
    "Slow computer",
    "Password reset",
    "Blue screen (BSOD)",
    "Printer issues",
    "Virus & malware",
    "Software installation",
    "Email problems",
    "Battery issues",
    "Screen & display",
    "Keyboard & mouse",
    "Disk space",
    "Sound & audio",
    "Windows Update",
    "Data backup & recovery",
]


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/init", methods=["GET"])
def init_data():
    return jsonify({
        "suggestions": get_suggested_questions(kb, n=6),
        "topics": TOPICS,
    })


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    user_message = (data.get("message") or "").strip()
    history = data.get("history") or []

    if not user_message:
        return jsonify({"error": "Message cannot be empty."}), 400

    result = get_response(user_message, kb, history)
    return jsonify(result)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)

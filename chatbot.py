# chatbot.py — Core logic for the IT Helpdesk chatbot
# Uses fuzzy string matching to map user messages to intents.

import json
import random
import re
import os
from datetime import datetime
from rapidfuzz import fuzz, process

KB_PATH = os.path.join(os.path.dirname(__file__), "knowledge_base.json")

FUZZY_THRESHOLD = 65   # minimum score to consider a match valid
EXACT_BOOST = 30       # bonus when the matched pattern is a substring of the input
TOP_N_PATTERNS = 5     # how many candidate patterns RapidFuzz returns


def load_knowledge_base(path=KB_PATH):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def preprocess(text):
    """Lowercase, strip punctuation, and collapse whitespace."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s']", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


def get_best_match(user_input, knowledge_base):
    """
    Find the best matching intent for a user message.

    Builds a flat list of (pattern, intent_tag) pairs, runs fuzzy matching
    via RapidFuzz, and applies a small bonus when the pattern is an exact
    substring of the input. Returns (tag, score) or (None, 0) if nothing
    scores above the threshold.
    """
    cleaned = preprocess(user_input)
    intents = knowledge_base.get("intents", [])

    # collect all patterns, skipping the catch-all "default" intent
    pattern_map = []
    for intent in intents:
        if intent["tag"] == "default":
            continue
        for pattern in intent.get("patterns", []):
            pattern_map.append((pattern.lower(), intent["tag"]))

    if not pattern_map:
        return None, 0.0

    patterns_only = [p[0] for p in pattern_map]

    results = process.extract(
        cleaned,
        patterns_only,
        scorer=fuzz.token_set_ratio,
        limit=TOP_N_PATTERNS,
    )

    best_tag = None
    best_score = 0.0

    for matched_pattern, score, idx in results:
        bonus = EXACT_BOOST if matched_pattern in cleaned else 0
        final_score = score + bonus
        if final_score > best_score:
            best_score = final_score
            best_tag = pattern_map[idx][1]

    if best_score < FUZZY_THRESHOLD:
        return None, best_score

    return best_tag, best_score


def get_response(user_input, knowledge_base, conversation_history):
    """
    Return a response dict for the given user message.

    Keys: response, follow_ups, intent, confidence, timestamp.
    """
    intents = knowledge_base.get("intents", [])
    intent_map = {intent["tag"]: intent for intent in intents}

    best_tag, confidence = get_best_match(user_input, knowledge_base)

    if best_tag and best_tag in intent_map:
        matched = intent_map[best_tag]
    else:
        matched = intent_map.get("default", {})
        best_tag = "default"

    responses = matched.get("responses", ["I'm not sure how to help with that."])
    follow_ups = matched.get("follow_ups", [])

    response_text = _pick_response(responses, conversation_history, best_tag)

    return {
        "response": response_text,
        "follow_ups": follow_ups[:3],
        "intent": best_tag,
        "confidence": round(min(confidence, 100), 1),
        "timestamp": datetime.now().strftime("%H:%M"),
    }


def _pick_response(responses, history, tag):
    """Pick a response that wasn't used recently for the same intent."""
    if len(responses) == 1:
        return responses[0]

    recently_used = {
        msg.get("response", "")
        for msg in history[-6:]
        if msg.get("intent") == tag
    }

    fresh = [r for r in responses if r not in recently_used]
    return random.choice(fresh if fresh else responses)


def add_to_history(history, role, content, intent="", confidence=0.0, response=""):
    """Append a turn to the conversation history and return it."""
    history.append({
        "role": role,
        "content": content,
        "intent": intent,
        "confidence": confidence,
        "response": response,
        "timestamp": datetime.now().strftime("%H:%M"),
    })
    return history


def summarise_history(history):
    """Return a plain-text export of the conversation."""
    lines = []
    for turn in history:
        prefix = "You" if turn["role"] == "user" else "Bot"
        lines.append(f"[{turn.get('timestamp', '')}] {prefix}: {turn['content']}")
    return "\n".join(lines)


def get_suggested_questions(knowledge_base, n=6):
    """Return a random sample of starter questions from the knowledge base."""
    suggestions = knowledge_base.get("suggested_questions", [])
    return random.sample(suggestions, min(n, len(suggestions)))


if __name__ == "__main__":
    kb = load_knowledge_base()
    history = []
    print("IT Helpdesk Assistant — console mode (type 'quit' to exit)\n")

    while True:
        user_msg = input("You: ").strip()
        if user_msg.lower() in {"quit", "exit", "bye"}:
            print("Bot: Goodbye!")
            break
        if not user_msg:
            continue

        result = get_response(user_msg, kb, history)
        history = add_to_history(history, "user", user_msg)
        history = add_to_history(
            history, "assistant", result["response"],
            intent=result["intent"], confidence=result["confidence"],
            response=result["response"],
        )

        print(f"\nBot [{result['intent']} | {result['confidence']}%]: {result['response']}")
        if result["follow_ups"]:
            print("  Follow-ups:", " | ".join(result["follow_ups"]))
        print()

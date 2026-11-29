import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from chatbot import (
    add_to_history,
    get_best_match,
    get_response,
    get_suggested_questions,
    load_knowledge_base,
    preprocess,
    summarise_history,
)


@pytest.fixture(scope="module")
def kb():
    return load_knowledge_base()


@pytest.fixture
def empty_history():
    return []


class TestKnowledgeBase:
    def test_kb_loads_successfully(self, kb):
        assert kb is not None
        assert isinstance(kb, dict)

    def test_kb_has_intents(self, kb):
        assert "intents" in kb
        assert isinstance(kb["intents"], list)
        assert len(kb["intents"]) > 0

    def test_kb_has_suggested_questions(self, kb):
        assert "suggested_questions" in kb
        assert len(kb["suggested_questions"]) > 0

    def test_all_intents_have_required_fields(self, kb):
        for intent in kb["intents"]:
            assert "tag" in intent
            assert "patterns" in intent
            assert "responses" in intent

    def test_all_intents_have_at_least_one_response(self, kb):
        for intent in kb["intents"]:
            assert len(intent["responses"]) >= 1

    def test_default_intent_exists(self, kb):
        tags = [i["tag"] for i in kb["intents"]]
        assert "default" in tags

    def test_expected_core_intents_present(self, kb):
        required = {
            "greeting",
            "farewell",
            "thanks",
            "wifi_not_working",
            "slow_computer",
            "forgot_password",
            "blue_screen",
            "printer_issues",
            "virus_malware",
            "software_installation",
            "email_issues",
        }
        tags = {i["tag"] for i in kb["intents"]}
        assert not (required - tags)


class TestPreprocess:
    def test_lowercases_input(self):
        assert preprocess("HELLO WORLD") == "hello world"

    def test_strips_whitespace(self):
        assert preprocess("  hello  ") == "hello"

    def test_collapses_spaces(self):
        assert preprocess("hello   world") == "hello world"

    def test_removes_punctuation(self):
        result = preprocess("hello! how are you?")
        assert "!" not in result
        assert "?" not in result

    def test_keeps_apostrophes(self):
        result = preprocess("I can't login")
        assert "'" in result or "cant" in result

    def test_empty_string(self):
        assert preprocess("") == ""

    def test_numbers_preserved(self):
        assert "404" in preprocess("error code 404")


class TestIntentMatching:
    def test_wifi_intent_exact(self, kb):
        tag, _ = get_best_match("wifi not working", kb)
        assert tag == "wifi_not_working"

    def test_slow_computer_intent(self, kb):
        tag, _ = get_best_match("my computer is running slow", kb)
        assert tag == "slow_computer"

    def test_forgot_password_intent(self, kb):
        tag, _ = get_best_match("I forgot my password", kb)
        assert tag == "forgot_password"

    def test_blue_screen_intent(self, kb):
        tag, _ = get_best_match("blue screen of death", kb)
        assert tag == "blue_screen"

    def test_printer_intent(self, kb):
        tag, _ = get_best_match("printer not working", kb)
        assert tag == "printer_issues"

    def test_virus_intent(self, kb):
        tag, _ = get_best_match("I think I have a virus", kb)
        assert tag == "virus_malware"

    def test_greeting_intent(self, kb):
        tag, _ = get_best_match("hello", kb)
        assert tag == "greeting"

    def test_farewell_intent(self, kb):
        tag, _ = get_best_match("goodbye", kb)
        assert tag == "farewell"

    def test_wifi_with_typo(self, kb):
        tag, _ = get_best_match("wfi not workng", kb)
        assert tag == "wifi_not_working"

    def test_slow_pc_variant(self, kb):
        tag, _ = get_best_match("pc is very slow", kb)
        assert tag == "slow_computer"

    def test_internet_down_variant(self, kb):
        tag, _ = get_best_match("no internet connection", kb)
        assert tag == "wifi_not_working"

    def test_account_locked_variant(self, kb):
        tag, _ = get_best_match("my account is locked", kb)
        assert tag == "forgot_password"

    def test_unknown_input_returns_default(self, kb):
        tag, _ = get_best_match("xyzzy flibbertigibbet qwerty", kb)
        assert tag is None or tag == "default"

    def test_empty_input_handled(self, kb):
        tag, _ = get_best_match("", kb)
        assert tag is None or tag == "default"

    def test_confidence_in_valid_range(self, kb):
        _, score = get_best_match("wifi not working", kb)
        assert 0 <= score <= 130


class TestResponseGeneration:
    def test_response_is_dict(self, kb, empty_history):
        result = get_response("wifi not working", kb, empty_history)
        assert isinstance(result, dict)

    def test_response_has_required_keys(self, kb, empty_history):
        result = get_response("hello", kb, empty_history)
        for key in ("response", "follow_ups", "intent", "confidence", "timestamp"):
            assert key in result

    def test_response_text_is_non_empty(self, kb, empty_history):
        result = get_response("my printer is broken", kb, empty_history)
        assert result["response"].strip() != ""

    def test_follow_ups_is_list(self, kb, empty_history):
        result = get_response("wifi issue", kb, empty_history)
        assert isinstance(result["follow_ups"], list)

    def test_follow_ups_capped_at_3(self, kb, empty_history):
        result = get_response("wifi not working", kb, empty_history)
        assert len(result["follow_ups"]) <= 3

    def test_confidence_is_numeric(self, kb, empty_history):
        result = get_response("blue screen error", kb, empty_history)
        assert isinstance(result["confidence"], (int, float))

    def test_intent_is_string(self, kb, empty_history):
        result = get_response("printer offline", kb, empty_history)
        assert isinstance(result["intent"], str)

    def test_timestamp_format(self, kb, empty_history):
        result = get_response("hello", kb, empty_history)
        ts = result["timestamp"]
        assert len(ts) == 5 and ts[2] == ":"

    def test_unknown_input_uses_default_response(self, kb, empty_history):
        result = get_response("asdfghjklzxcvbnm", kb, empty_history)
        assert result["intent"] == "default"
        assert result["response"].strip() != ""


class TestConversationHistory:
    def test_add_user_message(self):
        history = add_to_history([], "user", "Hello")
        assert len(history) == 1
        assert history[0]["role"] == "user"
        assert history[0]["content"] == "Hello"

    def test_add_assistant_message(self):
        history = add_to_history([], "assistant", "Hi!", intent="greeting", confidence=90.0)
        assert history[0]["role"] == "assistant"
        assert history[0]["intent"] == "greeting"
        assert history[0]["confidence"] == 90.0

    def test_history_grows_correctly(self, kb):
        history = []
        for msg in ["hello", "my wifi is not working", "thanks"]:
            result = get_response(msg, kb, history)
            history = add_to_history(history, "user", msg)
            history = add_to_history(
                history,
                "assistant",
                result["response"],
                intent=result["intent"],
                confidence=result["confidence"],
                response=result["response"],
            )
        assert len(history) == 6

    def test_summarise_history_produces_string(self, kb):
        history = []
        result = get_response("hello", kb, history)
        history = add_to_history(history, "user", "hello")
        history = add_to_history(history, "assistant", result["response"])
        summary = summarise_history(history)
        assert isinstance(summary, str)
        assert "You" in summary
        assert "Bot" in summary

    def test_empty_history_summary(self):
        assert summarise_history([]) == ""


class TestSuggestedQuestions:
    def test_returns_list(self, kb):
        assert isinstance(get_suggested_questions(kb), list)

    def test_respects_n_parameter(self, kb):
        for n in [1, 3, 6, 10]:
            assert len(get_suggested_questions(kb, n=n)) <= n

    def test_suggestions_are_strings(self, kb):
        for s in get_suggested_questions(kb, n=5):
            assert isinstance(s, str) and len(s) > 0

    def test_suggestions_are_unique(self, kb):
        suggestions = get_suggested_questions(kb, n=8)
        assert len(suggestions) == len(set(suggestions))


class TestConversationFlow:
    def test_full_it_support_conversation(self, kb):
        conversation = [
            ("hello", "greeting"),
            ("my wifi keeps dropping", "wifi_not_working"),
            ("my laptop is also very slow", "slow_computer"),
            ("I think I may have a virus", "virus_malware"),
            ("how do I install antivirus software", "software_installation"),
            ("thank you so much", "thanks"),
            ("bye", "farewell"),
        ]

        history = []
        for user_msg, expected_intent in conversation:
            result = get_response(user_msg, kb, history)
            history = add_to_history(history, "user", user_msg)
            history = add_to_history(
                history,
                "assistant",
                result["response"],
                intent=result["intent"],
                confidence=result["confidence"],
                response=result["response"],
            )
            assert result["intent"] == expected_intent

    def test_response_variety_over_multiple_turns(self, kb):
        history = []
        responses = set()
        for _ in range(6):
            result = get_response("hello", kb, history)
            history = add_to_history(history, "user", "hello")
            history = add_to_history(
                history,
                "assistant",
                result["response"],
                intent="greeting",
                response=result["response"],
            )
            responses.add(result["response"])

        assert len(responses) >= 2

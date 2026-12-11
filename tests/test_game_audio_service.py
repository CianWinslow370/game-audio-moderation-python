from src.game_audio_service import choose_action


class FakeMessage:
    content = "ACTION=review, REASON=harassment"


class FakeResponse:
    choices = [type("Choice", (), {"message": FakeMessage()})()]


def test_harmful_player_text_enters_review_queue(monkeypatch):
    class FakeCompletions:
        def create(self, **kwargs):
            assert kwargs["model"] == "auto"
            assert "transcript=target them" in kwargs["messages"][1]["content"]
            return FakeResponse()

    class FakeClient:
        chat = type("Chat", (), {"completions": FakeCompletions()})()

    monkeypatch.setenv("INFRAI_API_KEY", "test-key")
    monkeypatch.setattr("src.game_audio_service.OpenAI", lambda **kwargs: FakeClient())
    decision = choose_action("player-7", "target them")
    assert decision.action == "review"
    assert decision.reason == "harassment"

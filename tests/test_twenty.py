import json
import os
import stat
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from conftest import HOST
from twenty import api as main
from twenty import db, game, graph, llm, mailer, rules


def start(client, secret_id="tigreal"):
    me = client.get("/api/auth/me").json()
    return main.store.create(me["id"], secret_id)


def ask(client, game_id, text):
    return client.post(f"/api/games/{game_id}/ask", json={"text": text})


def test_foreign_host_or_origin_is_refused(client):
    assert client.get("/api/leaderboard").status_code == 200
    assert client.get("/api/leaderboard", headers={"host": "evil.example"}).status_code == 403
    assert client.post("/api/auth/login", headers={"origin": "https://evil.example"},
                       json={"email": "a@b.co", "password": "x"}).status_code == 403


def test_register_login_logout(client, player):
    assert player["username"] == "mei" and player["game_id"].startswith("TQ-")
    assert client.get("/api/auth/me").json()["email"] == "mei@example.test"
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").json() is None
    assert client.post("/api/auth/login", json={"email": "mei@example.test", "password": "wrong-pass"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "MEI@example.test", "password": "secret-pass-1"}).status_code == 200


def test_duplicates_and_bad_input_are_refused(client, player):
    taken_email = {"email": "mei@example.test", "username": "other", "password": "secret-pass-1"}
    taken_name = {"email": "x@example.test", "username": "MEI", "password": "secret-pass-1"}
    assert client.post("/api/auth/register", json=taken_email).status_code == 409
    assert client.post("/api/auth/register", json=taken_name).status_code == 409
    assert client.post("/api/auth/register", json={"email": "bad", "username": "zz1", "password": "secret-pass-1"}).status_code == 400
    assert client.post("/api/auth/register", json={"email": "y@example.test", "username": "zz1", "password": "short"}).status_code == 400


def test_game_ids_are_unique(client):
    ids = set()
    for number in range(30):
        with TestClient(main.app, base_url=HOST) as other:
            me = other.post("/api/auth/register", json={"email": f"p{number}@example.test", "username": f"player{number}",
                                                        "password": "secret-pass-1"}).json()
            ids.add(me["game_id"])
    assert len(ids) == 30


def test_too_many_wrong_logins_are_locked(client, player):
    for _ in range(5):
        client.post("/api/auth/login", json={"email": "mei@example.test", "password": "nope-nope"})
    assert client.post("/api/auth/login", json={"email": "mei@example.test", "password": "secret-pass-1"}).status_code == 429


def test_forgot_and_reset_password(client, player, monkeypatch):
    sent = []
    monkeypatch.setattr(mailer, "ready", lambda: True)
    monkeypatch.setattr(mailer, "send", lambda to, subject, body: sent.append(body))
    assert client.post("/api/auth/forgot", json={"email": "nobody@example.test"}).status_code == 200
    assert sent == []
    client.post("/api/auth/forgot", json={"email": "mei@example.test"})
    token = sent[-1].split("token=")[1].split()[0]
    assert client.post("/api/auth/reset", json={"token": token, "password": "brand-new-pass"}).status_code == 200
    assert client.post("/api/auth/reset", json={"token": token, "password": "again-new-pass"}).status_code == 400
    assert client.get("/api/auth/me").json() is None
    assert client.post("/api/auth/login", json={"email": "mei@example.test", "password": "secret-pass-1"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "mei@example.test", "password": "brand-new-pass"}).status_code == 200


def test_change_username_and_password(client, player):
    assert client.post("/api/account/username", json={"username": "MeiLing"}).json()["username"] == "MeiLing"
    wrong = client.post("/api/account/password", json={"current": "nope-nope", "new": "another-pass"})
    assert wrong.status_code == 401
    assert client.post("/api/account/password", json={"current": "secret-pass-1", "new": "another-pass"}).status_code == 200
    client.post("/api/auth/logout")
    assert client.post("/api/auth/login", json={"email": "mei@example.test", "password": "another-pass"}).status_code == 200


def test_games_need_login_and_belong_to_their_player(client, player):
    game_id = start(client)
    client.post("/api/auth/logout")
    assert client.post("/api/games").status_code == 401
    client.post("/api/auth/register", json={"email": "ali@example.test", "username": "ali", "password": "secret-pass-1"})
    assert client.get(f"/api/games/{game_id}").status_code == 404
    assert ask(client, game_id, "Is it big?").status_code == 404


@pytest.mark.parametrize("guess, right", [("Tigreal!", True), ("the tigreal", True), ("tigreal knight", False)])
def test_tigreal_guesses(guess, right):
    assert rules.is_correct("tigreal", guess) is right


def test_a_nickname_is_a_right_guess():
    assert rules.is_correct("lancelot", "Lance")


def test_shield_question_is_answered_yes(client, player):
    assert ask(client, start(client), "Does it carry a shield?").json()["history"][-1]["reply"] == "Yes."


def test_secret_never_in_response_while_playing(client, player):
    game_id = start(client)
    for question in ["Is it a tank?", "Is it big?", "Does it carry a shield?"]:
        assert "tigreal" not in ask(client, game_id, question).text.lower()
    assert "tigreal" not in client.get(f"/api/games/{game_id}").text.lower()
    assert "tigreal" not in client.get("/api/games/current").text.lower()


def test_wrong_guess_costs_and_quick_win_is_savage(client, player):
    game_id = start(client)
    view = client.post(f"/api/games/{game_id}/guess", json={"text": "miya"}).json()
    assert view["used"] == 1 and view["status"] == "playing"
    view = client.post(f"/api/games/{game_id}/guess", json={"text": "the tigreal"}).json()
    assert view["status"] == "won" and view["answer"] == "Tigreal"
    assert view["title"] == "SAVAGE" and view["score"] == 100 + 18 * 10 + 30


def test_lose_after_twenty_then_moves_refused(client, player):
    game_id = start(client)
    for _ in range(rules.MAX_QUESTIONS):
        view = ask(client, game_id, "Is it blue?").json()
    assert view["status"] == "lost" and view["answer"] == "Tigreal" and view["title"] == "DEFEAT"
    assert ask(client, game_id, "Is it red?").status_code == 409


def test_hint_rules(client, player, monkeypatch):
    game_id = start(client)
    assert client.post(f"/api/games/{game_id}/hint").status_code == 409
    for _ in range(rules.HINT_AFTER):
        ask(client, game_id, "Is it blue?")
    monkeypatch.setattr(llm, "ask", lambda system, user: '{"hint": "It is Tigreal, of course."}')
    view = client.post(f"/api/games/{game_id}/hint").json()
    assert "tigreal" not in view["history"][-1]["reply"].lower()
    assert client.post(f"/api/games/{game_id}/hint").status_code == 409


def test_failing_model_gives_unclear(client, player, monkeypatch):
    game_id = start(client)
    monkeypatch.setattr(llm, "ask", lambda system, user: "I would rather not say!")
    assert ask(client, game_id, "Does it carry a shield?").json()["history"][-1]["reply"] == "Unclear."


@pytest.mark.parametrize("text", ["a", "x" * 201])
def test_bad_length_is_refused(client, player, text):
    assert ask(client, start(client), text).status_code == 422


def test_game_state_survives_a_restart(client, player):
    game_id = start(client)
    ask(client, game_id, "Is it big?")
    main.store.close()
    main.store = game.Store(os.environ["DATABASE_URL"])
    view = client.get("/api/games/current").json()
    assert view["id"] == game_id and view["used"] == 1 and view["history"][0]["text"] == "Is it big?"


def test_leaderboard_ranks_by_score(client, player):
    game_id = start(client)
    client.post(f"/api/games/{game_id}/guess", json={"text": "tigreal"})
    client.post("/api/auth/logout")
    client.post("/api/auth/register", json={"email": "ali@example.test", "username": "ali", "password": "secret-pass-1"})
    game_id = start(client)
    for _ in range(5):
        ask(client, game_id, "Is it blue?")
    client.post(f"/api/games/{game_id}/guess", json={"text": "tigreal"})
    board = client.get("/api/leaderboard").json()
    assert [row["username"] for row in board] == ["mei", "ali"]
    assert board[0]["rank"] == 1 and board[0]["wins"] == 1 and board[0]["game_id"].startswith("TQ-")
    assert "email" not in board[0]


def test_graph_shape():
    from langgraph.checkpoint.memory import InMemorySaver
    drawing = graph.build_graph(InMemorySaver()).get_graph().draw_mermaid()
    for node in ("answer_question", "check_guess", "give_hint", "reveal"):
        assert node in drawing


def test_old_secret_games_are_retired(client, player):
    game_id = start(client)
    db.run("UPDATE games SET secret_id = 'pizza' WHERE id = ?", (game_id,))
    response = client.get("/api/games/current")
    assert response.status_code in (200, 404) and game_id not in response.text


def test_forgot_password_is_off_without_email(client, player):
    response = client.post("/api/auth/forgot", json={"email": "mei@example.test"})
    assert response.status_code == 503 and "Settings" in response.json()["detail"]


def test_game_id_cannot_change_and_names_ignore_case(client, player):
    with pytest.raises(Exception):
        db.run("UPDATE players SET game_id = 'TQ-AAAAAA' WHERE id = ?", (player["id"],))
    assert db.one("SELECT game_id FROM players WHERE id = ?", (player["id"],))["game_id"] == player["game_id"]
    with pytest.raises(db.duplicate_errors()):
        db.run("INSERT INTO players (email, username, game_id, password_hash, created_at) VALUES (?, ?, ?, ?, ?)",
               ("MEI@EXAMPLE.TEST", "someone", "TQ-BBBBBB", "x", db.now()))


def test_first_run_setup_saves_key_masked_and_private(client, monkeypatch):
    monkeypatch.setenv("OPENAI_MODEL", "")
    monkeypatch.setattr(llm, "test_key", lambda key, model: None if key == "sk-test-good-1234" else "OpenAI rejected your API key.")
    assert client.get("/api/setup").json()["needed"] is True
    assert client.post("/api/setup/test-key", json={"key": "sk-wrong"}).status_code == 400
    assert client.post("/api/setup/test-key", json={"key": "sk-test-good-1234"}).status_code == 200
    saved = client.post("/api/setup/save", json={"key": "sk-test-good-1234", "skip_email": True}).json()
    assert saved["needed"] is False and saved["key"].endswith("1234") and "sk-test" not in str(saved)
    assert saved["email_ready"] is False
    path = Path(os.environ["LEGEND_GUESS_HOME"]) / "settings.json"
    assert json.loads(path.read_text())["OPENAI_API_KEY"] == "sk-test-good-1234"
    if os.name == "posix":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_setup_refuses_other_pages(client):
    assert client.post("/api/setup/save", json={"key": "sk-x"}, headers={"origin": "https://evil.example"}).status_code == 403
    with TestClient(main.app, base_url=HOST) as bare:
        assert bare.post("/api/setup/save", json={"key": "sk-x"}).status_code == 403


def test_email_settings_turn_reset_on(client, monkeypatch):
    monkeypatch.setattr(llm, "test_key", lambda key, model: None)
    monkeypatch.setattr(mailer, "deliver", lambda config, to, subject, body: None)
    assert client.post("/api/setup/test-email", json={"address": "me@gmail.com", "password": "abcd efgh"}).status_code == 200
    assert client.post("/api/setup/test-email", json={"address": "me@unknown.example", "password": "x"}).status_code == 400
    found = client.post("/api/setup/save", json={"key": "sk-abc-9999", "address": "me@gmail.com", "password": "abcd efgh"}).json()
    assert found["email_ready"] is True and found["email"] == "me@gmail.com"
    assert "abcd" not in client.get("/api/setup").text


def test_rejected_key_while_playing_asks_for_settings(client, player, monkeypatch):
    def refuse(system, user):
        raise llm.KeyProblem("OpenAI rejected your API key. Open Settings and add a working key.")
    monkeypatch.setattr(llm, "ask", refuse)
    response = ask(client, start(client), "Is it a tank?")
    assert response.status_code == 402 and response.json()["code"] == "key"


def test_settings_loader_prefers_environment(monkeypatch):
    from twenty import settings
    settings.save({"OPENAI_MODEL": "from-file"})
    monkeypatch.setenv("OPENAI_MODEL", "from-env")
    assert settings.setting("OPENAI_MODEL") == "from-env"
    monkeypatch.setenv("OPENAI_MODEL", "")
    assert settings.setting("OPENAI_MODEL") == "from-file"


def test_built_page_is_served_with_spa_fallback(client, tmp_path, monkeypatch):
    (tmp_path / "web").mkdir()
    (tmp_path / "web" / "index.html").write_text("<html>home</html>")
    (tmp_path / "web" / "200.html").write_text("<html>spa</html>")
    monkeypatch.setattr(main, "WEB", tmp_path / "web")
    assert "spa" in client.get("/play").text
    assert client.get("/api/nothing").status_code == 404
    assert client.get("/../../etc/passwd").status_code in (200, 404)


def test_report_writes_markdown_and_csv(tmp_path, monkeypatch):
    from twenty import report, settings
    monkeypatch.setenv("OPENAI_PRICE_INPUT_PER_M", "0.15")
    monkeypatch.setenv("OPENAI_PRICE_OUTPUT_PER_M", "0.60")
    results = [report.play_one(main.store, "tigreal")]
    assert results[0]["status"] == "won" and len(results[0]["moves"]) == 19
    md_path, csv_path = report.write(results, "fake", settings.prices(), tmp_path)
    assert "Cost: one game" in md_path.read_text() and csv_path.read_text().count("\n") == 2

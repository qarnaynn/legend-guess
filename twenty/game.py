import threading
import uuid

import sqlite3
from pathlib import Path

from . import db
from . import graph
from . import rules
from . import settings

ACTIONS = ("ask", "guess", "hint")
OVER = ("won", "lost")


class Store:
    def __init__(self, url: str | None = None):
        url = url or settings.database_url()
        if db.is_postgres(url):
            from langgraph.checkpoint.postgres import PostgresSaver
            from psycopg import Connection
            from psycopg.rows import dict_row

            self.connection = Connection.connect(url, autocommit=True, prepare_threshold=0, row_factory=dict_row)
            self.saver = PostgresSaver(self.connection)
        else:
            from langgraph.checkpoint.sqlite import SqliteSaver

            where = db.sqlite_path(url)
            if where != ":memory:":
                where = str(Path(where).with_name(Path(where).stem + "_checkpoints.db"))
            self.connection = sqlite3.connect(where, check_same_thread=False)
            self.saver = SqliteSaver(self.connection)
        self.saver.setup()
        self.graph = graph.build_graph(self.saver)
        self.locks = {}
        self.locks_guard = threading.Lock()

    def close(self):
        self.connection.close()

    def create(self, player_id: int | None = None, secret_id: str | None = None) -> str:
        if secret_id is not None and secret_id not in rules.BY_ID:
            raise rules.BadMove("Unknown secret.")
        game_id = uuid.uuid4().hex
        db.run("INSERT INTO games (id, player_id, secret_id, started_at) VALUES (?, ?, ?, ?)",
               (game_id, player_id, secret_id or rules.pick_secret(), db.now()))
        return game_id

    def row(self, game_id: str, player_id: int | None = None) -> dict:
        found = db.one("SELECT * FROM games WHERE id = ?", (game_id,))
        if not found or (player_id is not None and found["player_id"] != player_id):
            raise KeyError(game_id)
        return dict(found)

    def current(self, player_id: int) -> str | None:
        known = ", ".join("?" for _ in rules.BY_ID)
        db.run(f"UPDATE games SET status = 'retired' WHERE status = 'playing' AND secret_id NOT IN ({known})",
               tuple(rules.BY_ID))
        found = db.one("SELECT id FROM games WHERE player_id = ? AND status = 'playing' "
                       "ORDER BY started_at DESC LIMIT 1", (player_id,))
        return found["id"] if found else None

    def lock(self, game_id: str) -> threading.Lock:
        with self.locks_guard:
            return self.locks.setdefault(game_id, threading.Lock())

    def state(self, game_id: str) -> dict:
        return self.graph.get_state({"configurable": {"thread_id": game_id}}).values or {}

    def check(self, game_id: str, turn: dict) -> dict:
        state = self.state(game_id)
        action = turn.get("action")
        if action not in ACTIONS:
            raise rules.BadMove("Choose ask, guess or hint.")
        if state.get("status") in OVER:
            raise rules.BadMove("This game is over. Start a new game.")
        if action == "hint":
            if state.get("hinted"):
                raise rules.BadMove("You have already used your hint.")
            if state.get("used", 0) < rules.HINT_AFTER:
                raise rules.BadMove(f"The hint unlocks after {rules.HINT_AFTER} questions.")
            return {"action": "hint", "text": ""}
        return {"action": action, "text": rules.clean_line(turn.get("text", ""))}

    def play(self, game_id: str, turn: dict, player_id: int | None = None) -> dict:
        game = self.row(game_id, player_id)
        turn = self.check(game_id, turn)
        self.graph.invoke({"turn": turn, "secret_id": game["secret_id"]}, {"configurable": {"thread_id": game_id}})
        state = self.state(game_id)
        status, used, hinted = state.get("status", "playing"), state.get("used", 0), bool(state.get("hinted"))
        db.run("""UPDATE games SET status = ?, used = ?, hinted = ?, score = ?,
                  finished_at = CASE WHEN ? IN ('won', 'lost') THEN ? END WHERE id = ?""",
               (status, used, int(hinted), rules.score(status, used, hinted), status, db.now(), game_id))
        return self.view(game_id, player_id)

    def streak(self, player_id: int | None) -> int:
        if player_id is None:
            return 0
        count = 0
        for row in db.query("SELECT status FROM games WHERE player_id = ? AND status IN ('won', 'lost') "
                            "ORDER BY finished_at DESC LIMIT 50", (player_id,)):
            if row["status"] != "won":
                break
            count += 1
        return count

    def view(self, game_id: str, player_id: int | None = None) -> dict:
        game = self.row(game_id, player_id)
        secret = rules.BY_ID[game["secret_id"]]
        state = self.state(game_id)
        used = state.get("used", 0)
        status = state.get("status", "playing")
        over = status in OVER
        return {"id": game_id, "category": secret["category"], "history": state.get("history", []), "used": used,
                "max": rules.MAX_QUESTIONS, "status": status,
                "hint_ready": not over and not state.get("hinted") and used >= rules.HINT_AFTER,
                "answer": secret["name"] if over else None,
                "score": rules.score(status, used, bool(state.get("hinted"))),
                "title": rules.win_title(status, used),
                "streak": self.streak(game["player_id"]) if over else 0}


def leaderboard(limit: int = 20) -> list[dict]:
    rows = db.query("""
        SELECT players.username, players.game_id,
               COALESCE(SUM(games.score), 0) AS score,
               COUNT(CASE WHEN games.status = 'won' THEN 1 END) AS wins,
               COUNT(CASE WHEN games.status IN ('won', 'lost') THEN 1 END) AS played,
               MIN(CASE WHEN games.status = 'won' THEN games.used END) AS best
        FROM players LEFT JOIN games ON games.player_id = players.id
        GROUP BY players.id
        HAVING COUNT(CASE WHEN games.status IN ('won', 'lost') THEN 1 END) > 0
        ORDER BY score DESC, wins DESC, best ASC, players.username ASC
        LIMIT ?""", (limit,))
    return [{"rank": number, **dict(row)} for number, row in enumerate(rows, 1)]


def stats(player_id: int) -> dict:
    row = db.one("""SELECT COALESCE(SUM(score), 0) AS score,
                           COUNT(CASE WHEN status = 'won' THEN 1 END) AS wins,
                           COUNT(CASE WHEN status IN ('won', 'lost') THEN 1 END) AS played,
                           MIN(CASE WHEN status = 'won' THEN used END) AS best
                    FROM games WHERE player_id = ?""", (player_id,))
    return dict(row)

import hashlib
import hmac
import re
import secrets

from . import db
from . import mailer

EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[A-Za-z]{2,}$")
USERNAME = re.compile(r"^[A-Za-z0-9_]{3,20}$")
MIN_PASSWORD, MAX_PASSWORD = 8, 128
SESSION_DAYS = 7
RESET_MINUTES = 30
RESETS_PER_DAY = 3
LOGIN_FAILS_PER_MINUTE = 5
GAME_ID_LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class AccountError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${digest.hex()}"


def check_password(password: str, stored: str) -> bool:
    try:
        _, salt, digest = stored.split("$")
        found = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1, dklen=32)
        return hmac.compare_digest(found.hex(), digest)
    except (ValueError, TypeError):
        return False


DUMMY = hash_password("no-such-player")


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def clean_email(email: str) -> str:
    email = (email or "").strip().lower()
    if len(email) > 254 or not EMAIL.match(email):
        raise AccountError("Enter a valid e-mail address.")
    return email


def clean_username(username: str) -> str:
    username = (username or "").strip()
    if not USERNAME.match(username):
        raise AccountError("Username: 3 to 20 letters, numbers or _.")
    return username


def clean_password(password: str) -> str:
    if not MIN_PASSWORD <= len(password or "") <= MAX_PASSWORD:
        raise AccountError(f"Password: {MIN_PASSWORD} to {MAX_PASSWORD} characters.")
    return password


def new_game_id() -> str:
    return "TQ-" + "".join(secrets.choice(GAME_ID_LETTERS) for _ in range(6))


def public(row: dict) -> dict:
    return {"id": row["id"], "email": row["email"], "username": row["username"], "game_id": row["game_id"],
            "created_at": row["created_at"]}


def register(email: str, username: str, password: str) -> dict:
    email, username, password = clean_email(email), clean_username(username), clean_password(password)
    if db.one("SELECT 1 FROM players WHERE lower(email) = lower(?)", (email,)):
        raise AccountError("This e-mail already has an account. Please log in.", 409)
    if db.one("SELECT 1 FROM players WHERE lower(username) = lower(?)", (username,)):
        raise AccountError("That username is taken.", 409)
    for _ in range(10):
        try:
            db.run("INSERT INTO players (email, username, game_id, password_hash, created_at) VALUES (?, ?, ?, ?, ?)",
                   (email, username, new_game_id(), hash_password(password), db.now()))
            break
        except db.duplicate_errors() as error:
            if "game_id" not in str(error):
                raise AccountError("This e-mail or username is already taken.", 409) from None
    else:
        raise AccountError("Could not create a game ID. Please try again.", 500)
    return public(db.one("SELECT * FROM players WHERE lower(email) = lower(?)", (email,)))


def login(email: str, password: str) -> dict:
    email = (email or "").strip().lower()
    fails = db.one("SELECT count(*) AS n FROM login_fails WHERE lower(email) = lower(?) AND created_at > ?",
                   (email, db.now(minutes=-1)))["n"]
    if fails >= LOGIN_FAILS_PER_MINUTE:
        raise AccountError("Too many wrong attempts. Please wait one minute.", 429)
    row = db.one("SELECT * FROM players WHERE lower(email) = lower(?)", (email,))
    right = check_password(password or "", row["password_hash"] if row else DUMMY)
    if not (row and right):
        db.run("INSERT INTO login_fails (email, created_at) VALUES (?, ?)", (email, db.now()))
        raise AccountError("Wrong e-mail or password.", 401)
    db.run("DELETE FROM login_fails WHERE lower(email) = lower(?)", (email,))
    return public(row)


def start_session(player_id: int) -> str:
    token = secrets.token_urlsafe(32)
    db.run("INSERT INTO sessions (token_hash, player_id, expires_at) VALUES (?, ?, ?)",
           (token_hash(token), player_id, db.now(days=SESSION_DAYS)))
    return token


def player_for(token: str | None) -> dict | None:
    if not token:
        return None
    row = db.one("""SELECT players.* FROM sessions JOIN players ON players.id = sessions.player_id
                    WHERE sessions.token_hash = ? AND sessions.expires_at > ?""", (token_hash(token), db.now()))
    return public(row) if row else None


def end_session(token: str | None):
    if token:
        db.run("DELETE FROM sessions WHERE token_hash = ?", (token_hash(token),))


def forgot_password(email: str, app_url: str):
    if not mailer.ready():
        raise AccountError("Password reset is off. Add an email in Settings.", 503)
    email = (email or "").strip().lower()
    row = db.one("SELECT id FROM players WHERE lower(email) = lower(?)", (email,))
    if not row:
        return
    asked = db.one("SELECT count(*) AS n FROM resets WHERE player_id = ? AND created_at > ?",
                   (row["id"], db.now(days=-1)))["n"]
    if asked >= RESETS_PER_DAY:
        raise AccountError(f"You can ask for {RESETS_PER_DAY} reset links a day. Try again tomorrow.", 429)
    token = secrets.token_urlsafe(32)
    db.run("UPDATE resets SET used = 1 WHERE player_id = ?", (row["id"],))
    db.run("INSERT INTO resets (token_hash, player_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
           (token_hash(token), row["id"], db.now(minutes=RESET_MINUTES), db.now()))
    mailer.send(email, "Reset your Legend Guess password",
                f"Open this link to choose a new password. It works once, for {RESET_MINUTES} minutes:\n"
                f"{app_url}/reset?token={token}\n\nIf you did not ask for this, ignore this e-mail.")


def reset_password(token: str, password: str):
    password = clean_password(password)
    row = db.one("SELECT player_id FROM resets WHERE token_hash = ? AND used = 0 AND expires_at > ?",
                 (token_hash(token or ""), db.now()))
    if not row:
        raise AccountError("This link has expired or was already used. Ask for a new one.")
    db.run("UPDATE resets SET used = 1 WHERE player_id = ?", (row["player_id"],))
    db.run("UPDATE players SET password_hash = ? WHERE id = ?", (hash_password(password), row["player_id"]))
    db.run("DELETE FROM sessions WHERE player_id = ?", (row["player_id"],))


def change_password(player_id: int, current: str, new: str, keep_token: str | None):
    new = clean_password(new)
    row = db.one("SELECT password_hash FROM players WHERE id = ?", (player_id,))
    if not row or not check_password(current or "", row["password_hash"]):
        raise AccountError("Your current password is wrong.", 401)
    db.run("UPDATE players SET password_hash = ? WHERE id = ?", (hash_password(new), player_id))
    db.run("DELETE FROM sessions WHERE player_id = ? AND token_hash <> ?", (player_id, token_hash(keep_token or "")))


def change_username(player_id: int, username: str) -> dict:
    username = clean_username(username)
    taken = db.one("SELECT id FROM players WHERE lower(username) = lower(?)", (username,))
    if taken and taken["id"] != player_id:
        raise AccountError("That username is taken.", 409)
    db.run("UPDATE players SET username = ? WHERE id = ?", (username, player_id))
    return public(db.one("SELECT * FROM players WHERE id = ?", (player_id,)))

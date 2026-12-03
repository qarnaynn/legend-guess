import json
import logging
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv

APP_NAME = "LegendGuess"
APP_SLUG = "legend-guess"
FROZEN = getattr(sys, "frozen", False)
ROOT = Path(__file__).resolve().parent.parent
RESOURCES = Path(getattr(sys, "_MEIPASS", ROOT))
DEFAULT_MODEL = "gpt-4o-mini"
SAVED = ("OPENAI_API_KEY", "OPENAI_MODEL", "MAIL_ADDRESS", "MAIL_APP_PASSWORD", "MAIL_SERVER", "MAIL_PORT")
PROVIDERS = {
    "gmail.com": ("smtp.gmail.com", 465), "googlemail.com": ("smtp.gmail.com", 465),
    "outlook.com": ("smtp-mail.outlook.com", 587), "hotmail.com": ("smtp-mail.outlook.com", 587),
    "live.com": ("smtp-mail.outlook.com", 587), "yahoo.com": ("smtp.mail.yahoo.com", 465),
}
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")

if not FROZEN:
    load_dotenv(ROOT / ".env", override=False)

logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def data_dir() -> Path:
    override = os.environ.get("LEGEND_GUESS_HOME", "").strip()
    if override:
        found = Path(override)
    elif sys.platform == "win32":
        found = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / APP_NAME
    elif sys.platform == "darwin":
        found = Path.home() / "Library" / "Application Support" / APP_NAME
    else:
        found = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / APP_SLUG
    found.mkdir(parents=True, exist_ok=True)
    if os.name == "posix":
        os.chmod(found, 0o700)
    return found


def settings_file() -> Path:
    return data_dir() / "settings.json"


def saved() -> dict:
    try:
        found = json.loads(settings_file().read_text(encoding="utf-8"))
        return {key: str(value) for key, value in found.items() if key in SAVED and value}
    except (OSError, ValueError):
        return {}


def write(values: dict):
    target = settings_file()
    temporary = target.with_suffix(".tmp")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        json.dump(values, handle, indent=2)
    os.replace(temporary, target)
    os.chmod(target, 0o600)


def save(values: dict):
    merged = {**saved(), **{key: str(value).strip() for key, value in values.items() if key in SAVED}}
    write({key: value for key, value in merged.items() if value})


def setting(name: str, default: str | None = None) -> str:
    value = os.environ.get(name, "").strip() or saved().get(name, "").strip()
    if value:
        return value
    if default is None:
        raise RuntimeError(f"{name} is not set.")
    return default


def openai_settings() -> dict:
    return {"api_key": setting("OPENAI_API_KEY", ""), "model": setting("OPENAI_MODEL", DEFAULT_MODEL)}


def is_fake() -> bool:
    return openai_settings()["model"].lower() == "fake"


def needs_setup() -> bool:
    return not is_fake() and not openai_settings()["api_key"]


def mail_server(address: str) -> tuple[str, int]:
    domain = address.rsplit("@", 1)[-1].lower()
    return PROVIDERS.get(domain, ("", 465))


def mail_settings() -> dict | None:
    address = setting("MAIL_ADDRESS", "")
    password = setting("MAIL_APP_PASSWORD", "").replace(" ", "")
    if not address or not password:
        return None
    server, port = mail_server(address)
    return {"address": address, "password": password, "server": setting("MAIL_SERVER", server),
            "port": int(setting("MAIL_PORT", str(port)))}


def masked(value: str) -> str:
    return f"••••{value[-4:]}" if value else ""


def database_url() -> str:
    found = setting("DATABASE_URL", "")
    if found:
        return found
    folder = data_dir() if FROZEN else ROOT / "data"
    folder.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{folder / 'game.db'}"


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", CONTROL.sub(" ", text or "")).strip()


def prices():
    try:
        return {"input": float(setting("OPENAI_PRICE_INPUT_PER_M")),
                "output": float(setting("OPENAI_PRICE_OUTPUT_PER_M"))}
    except (RuntimeError, ValueError):
        return None

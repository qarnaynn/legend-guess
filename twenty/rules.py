import re
import secrets

from . import settings

MAX_QUESTIONS = 20
HINT_AFTER = 10
MAX_LINE = 200

SECRETS = [
    {"id": "layla", "name": "Layla", "aliases": [], "category": "marksman",
     "facts": ["it is a marksman", "it is a woman", "it uses a big energy gun", "it attacks from long range", "it is from the moniyan empire", "it is a starter hero for new players", "it has blonde hair"]},
    {"id": "miya", "name": "Miya", "aliases": [], "category": "marksman",
     "facts": ["it is a marksman", "it is a woman", "it is an elf", "it shoots a bow and arrows", "it is from the azrya woodlands", "it uses moon power", "it attacks very fast"]},
    {"id": "granger", "name": "Granger", "aliases": [], "category": "marksman",
     "facts": ["it is a marksman", "it is a man", "it shoots a gun", "it carries a violin case", "it is a musician", "it has six bullets", "it hunts demons"]},
    {"id": "tigreal", "name": "Tigreal", "aliases": [], "category": "tank",
     "facts": ["it is a tank", "it is a man", "it is a knight", "it carries a shield", "it uses a big hammer", "it pulls enemies together", "it wears heavy armor"]},
    {"id": "franco", "name": "Franco", "aliases": [], "category": "tank",
     "facts": ["it is a tank", "it is a man", "it throws a hook", "it pulls enemies to it", "it uses an axe", "it is from the cold north", "it has a beard"]},
    {"id": "johnson", "name": "Johnson", "aliases": [], "category": "tank",
     "facts": ["it is a tank", "it is a man", "it is a robot", "it turns into a car", "it drives with a friend", "it crashes into enemies", "it is made of metal"]},
    {"id": "alucard", "name": "Alucard", "aliases": [], "category": "fighter",
     "facts": ["it is a fighter", "it is a man", "it uses a sword", "it hunts demons", "it heals from damage", "it has white hair", "it jumps on enemies"]},
    {"id": "zilong", "name": "Zilong", "aliases": [], "category": "fighter",
     "facts": ["it is a fighter", "it is a man", "it uses a spear", "it is a dragon warrior", "it throws enemies behind it", "it attacks very fast", "it is from the east"]},
    {"id": "balmond", "name": "Balmond", "aliases": [], "category": "fighter",
     "facts": ["it is a fighter", "it is a man", "it is an orc", "it uses a big axe", "it spins around", "it is very strong", "it has green skin"]},
    {"id": "chou", "name": "Chou", "aliases": [], "category": "fighter",
     "facts": ["it is a fighter", "it is a man", "it does kung fu", "it fights with fists and kicks", "it kicks enemies away", "it is a martial artist", "it wears no weapon"]},
    {"id": "saber", "name": "Saber", "aliases": [], "category": "assassin",
     "facts": ["it is an assassin", "it is a man", "it is a robot", "it uses flying swords", "it locks onto one enemy", "it is made of metal", "it is very fast"]},
    {"id": "gusion", "name": "Gusion", "aliases": [], "category": "assassin",
     "facts": ["it is an assassin", "it is a man", "it throws daggers", "it uses magic", "it is from a noble family", "it dashes a lot", "it has white hair"]},
    {"id": "fanny", "name": "Fanny", "aliases": [], "category": "assassin",
     "facts": ["it is an assassin", "it is a woman", "it flies with steel cables", "it uses blades", "it needs energy to move", "it is very hard to play", "it swings between walls"]},
    {"id": "lancelot", "name": "Lancelot", "aliases": ["lance"], "category": "assassin",
     "facts": ["it is an assassin", "it is a man", "it uses a thin sword", "it is a noble", "it dashes through enemies", "it is very handsome", "it is from the moniyan empire"]},
    {"id": "eudora", "name": "Eudora", "aliases": [], "category": "mage",
     "facts": ["it is a mage", "it is a woman", "it uses lightning", "it does big burst damage", "it stuns enemies", "it has blue power", "it is easy to play"]},
    {"id": "kagura", "name": "Kagura", "aliases": [], "category": "mage",
     "facts": ["it is a mage", "it is a woman", "it uses an umbrella", "it throws the umbrella", "it is from the east", "it wears a kimono", "it is a spirit master"]},
    {"id": "harith", "name": "Harith", "aliases": [], "category": "mage",
     "facts": ["it is a mage", "it is a man", "it has cat ears", "it uses time magic", "it dashes a lot", "it is from the leonin people", "it is a young boy"]},
    {"id": "nana", "name": "Nana", "aliases": [], "category": "mage",
     "facts": ["it is a mage", "it is a woman", "it has cat ears", "it throws a boomerang", "it turns enemies into a cat", "it is small and cute", "it is from the leonin people"]},
    {"id": "estes", "name": "Estes", "aliases": [], "category": "support",
     "facts": ["it is a support", "it is a man", "it is an elf", "it heals allies", "it is an elf king", "it uses moon power", "it is from the azrya woodlands"]},
    {"id": "angela", "name": "Angela", "aliases": [], "category": "support",
     "facts": ["it is a support", "it is a woman", "it is a doll", "it heals allies", "it can attach to a teammate", "it gives allies a shield", "it is small and cute"]},
]
BY_ID = {secret["id"]: secret for secret in SECRETS}
ARTICLES = ("a ", "an ", "the ")
SMALL_WORDS = {"is", "it", "a", "an", "the", "does", "do", "have", "has", "can", "you", "of", "in", "on", "to",
               "and", "or", "be", "are", "was", "with", "your", "my", "i", "that", "this", "at", "for", "by"}
WORD = re.compile(r"[a-z]+")


class BadMove(Exception):
    pass


def pick_secret() -> str:
    return secrets.choice(SECRETS)["id"]


def clean_line(text: str) -> str:
    line = settings.clean_text(text)
    if not 2 <= len(line) <= MAX_LINE:
        raise BadMove(f"Write 2 to {MAX_LINE} characters.")
    return line


def normal(text: str) -> str:
    text = " ".join(WORD.findall((text or "").lower()))
    for article in ARTICLES:
        if text.startswith(article):
            text = text[len(article):]
            break
    return text


def names(secret_id: str) -> list[str]:
    secret = BY_ID[secret_id]
    return [secret["name"], *secret["aliases"]]


def is_correct(secret_id: str, guess: str) -> bool:
    return normal(guess) in {normal(name) for name in names(secret_id)}


def mentions_secret(secret_id: str, text: str) -> bool:
    lower = (text or "").lower()
    return any(re.search(rf"\b{re.escape(name.lower())}\b", lower) for name in names(secret_id))


def fallback_hint(secret_id: str) -> str:
    fact = secrets.choice(BY_ID[secret_id]["facts"][1:])
    return fact[0].upper() + fact[1:] + "."


def meaningful(text: str) -> set[str]:
    words = set()
    for word in WORD.findall((text or "").lower()):
        if word in SMALL_WORDS:
            continue
        words.add(word)
        if len(word) > 3 and word.endswith("s"):
            words.add(word[:-1])
    return words


def practice_answer(secret_id: str, question: str) -> str:
    facts = set().union(*(meaningful(fact) for fact in BY_ID[secret_id]["facts"]))
    return "yes" if meaningful(question) & facts else "no"


TITLES = ((3, "SAVAGE"), (6, "MANIAC"), (10, "TRIPLE KILL"), (15, "DOUBLE KILL"), (MAX_QUESTIONS, "VICTORY"))


def score(status: str, used: int, hinted: bool) -> int:
    if status != "won":
        return 0
    return 100 + (MAX_QUESTIONS - used) * 10 + (0 if hinted else 30)


def win_title(status: str, used: int) -> str:
    if status == "lost":
        return "DEFEAT"
    if status != "won":
        return ""
    return next(title for limit, title in TITLES if used <= limit)

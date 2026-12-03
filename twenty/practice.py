import json
import re

from . import rules

SECRET = re.compile(r"The secret is ([a-z]+)\.")


def reply(system: str, user: str) -> str:
    found = SECRET.search(system or "")
    secret_id = found.group(1) if found and found.group(1) in rules.BY_ID else rules.SECRETS[0]["id"]
    if "one sentence hint" in (system or "").lower():
        return json.dumps({"hint": rules.fallback_hint(secret_id)})
    return json.dumps({"answer": rules.practice_answer(secret_id, user)})

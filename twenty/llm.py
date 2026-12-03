import json
import re

from langchain.chat_models import init_chat_model
from pydantic import BaseModel, ValidationError

from . import meter
from . import practice
from . import settings

OBJECT = re.compile(r"\{.*\}", re.DOTALL)
KEY_ERRORS = ("AuthenticationError", "PermissionDeniedError")


class BadReply(Exception):
    pass


class KeyProblem(Exception):
    pass


def get_llm(api_key: str | None = None, model: str | None = None, **extra):
    found = settings.openai_settings()
    return init_chat_model(model=model or found["model"], model_provider="openai", api_key=api_key or found["api_key"],
                           max_retries=1, timeout=30, stream_usage=True, **extra)


def key_problem(error: Exception) -> str | None:
    name = type(error).__name__
    text = str(error).lower()
    if name in KEY_ERRORS or "invalid_api_key" in text or "incorrect api key" in text:
        return "OpenAI rejected your API key. Open Settings and add a working key."
    if name == "RateLimitError" and ("insufficient_quota" in text or "quota" in text):
        return "Your OpenAI account has no credit left. Add credit or use another key in Settings."
    if name == "NotFoundError" and "model" in text:
        return "Your OpenAI key cannot use this model. Pick another model in Settings."
    return None


def count(text: str) -> int:
    try:
        import tiktoken

        return len(tiktoken.get_encoding("o200k_base").encode(text))
    except Exception:
        return max(1, round(len(text) / 4))


def tokens(message) -> tuple[int, int]:
    usage = getattr(message, "usage_metadata", None) or {}
    if usage.get("input_tokens") or usage.get("output_tokens"):
        return int(usage.get("input_tokens") or 0), int(usage.get("output_tokens") or 0)
    meta = getattr(message, "response_metadata", None) or {}
    found = meta.get("token_usage") or meta.get("usage") or {}
    if hasattr(found, "model_dump"):
        found = found.model_dump()
    return (int(found.get("prompt_tokens") or found.get("input_tokens") or 0),
            int(found.get("completion_tokens") or found.get("output_tokens") or 0))


def ask(system: str, user: str) -> str:
    if settings.is_fake():
        return practice.reply(system, user)
    if not settings.openai_settings()["api_key"]:
        raise KeyProblem("Add your OpenAI API key in Settings to play.")
    with meter.call() as record:
        try:
            message = get_llm().invoke([("system", system), ("human", user)])
        except Exception as error:
            problem = key_problem(error)
            if problem:
                raise KeyProblem(problem) from None
            raise
        record["input"], record["output"] = tokens(message)
        if not record["input"]:
            record["input"], record["output"] = count(system) + count(user) + 11, count(str(message.content)) + 1
            record["estimated"] = True
    content = message.content
    if isinstance(content, list):
        content = "".join(part.get("text", "") if isinstance(part, dict) else str(part) for part in content)
    return str(content)


def test_key(api_key: str, model: str) -> str | None:
    try:
        get_llm(api_key=api_key, model=model, max_tokens=5).invoke([("human", "Reply with: ok")])
    except Exception as error:
        return key_problem(error) or "Could not reach OpenAI. Check your internet connection and try again."
    return None


def ask_json(system: str, user: str, shape: type[BaseModel], tries: int = 2) -> BaseModel:
    fields = ", ".join(shape.model_fields)
    system = f"{system}\nReply with only a JSON object with the fields {fields}. No other text."
    for _ in range(tries):
        try:
            found = OBJECT.search(ask(system, user))
            if found:
                return shape.model_validate(json.loads(found.group(0)))
        except KeyProblem:
            raise
        except (ValidationError, ValueError):
            pass
        except Exception as error:
            raise BadReply(f"The model did not answer ({type(error).__name__}).") from None
    raise BadReply("The model gave an answer in the wrong shape.")

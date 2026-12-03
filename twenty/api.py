import argparse
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from . import accounts
from . import db
from . import game
from . import llm
from . import localweb
from . import mailer
from . import rules
from . import settings

COOKIE = "lg_session"
WEB = settings.RESOURCES / "web"
store: game.Store | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global store
    db.connect()
    store = store or game.Store()
    yield


app = FastAPI(title="Legend Guess", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
localweb.protect(app)


class Line(BaseModel):
    text: str = Field(min_length=2, max_length=rules.MAX_LINE)


class Register(BaseModel):
    email: str = Field(max_length=254)
    username: str = Field(max_length=20)
    password: str = Field(max_length=128)


class Login(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)


class Forgot(BaseModel):
    email: str = Field(max_length=254)


class Reset(BaseModel):
    token: str = Field(max_length=200)
    password: str = Field(max_length=128)


class KeyTest(BaseModel):
    key: str = Field(default="", max_length=300)
    model: str = Field(default="", max_length=80)


class MailTest(BaseModel):
    address: str = Field(default="", max_length=254)
    password: str = Field(default="", max_length=200)
    server: str = Field(default="", max_length=200)
    port: int | None = Field(default=None, ge=1, le=65535)


class SetupSave(KeyTest, MailTest):
    skip_email: bool = False


class Username(BaseModel):
    username: str = Field(max_length=20)


class Password(BaseModel):
    current: str = Field(max_length=128)
    new: str = Field(max_length=128)


@app.exception_handler(accounts.AccountError)
async def account_error(request: Request, error: accounts.AccountError):
    return JSONResponse({"detail": str(error)}, status_code=error.status)


@app.exception_handler(llm.KeyProblem)
async def key_problem(request: Request, error: llm.KeyProblem):
    return JSONResponse({"detail": str(error), "code": "key"}, status_code=402)


def app_url(request: Request) -> str:
    found = settings.setting("APP_URL", "")
    if found:
        return found.rstrip("/")
    origin = request.headers.get("origin", "")
    if localweb.origin_host(origin) in localweb.LOCAL_HOSTS:
        return origin.rstrip("/")
    return str(request.base_url).rstrip("/")


def set_cookie(response: Response, token: str):
    response.set_cookie(COOKIE, token, max_age=accounts.SESSION_DAYS * 86400, httponly=True, samesite="lax",
                        secure=False, path="/")


def player(request: Request) -> dict:
    found = accounts.player_for(request.cookies.get(COOKIE))
    if not found:
        raise HTTPException(401, "Please log in.")
    return found


def owned(game_id: str, me: dict):
    try:
        store.row(game_id, me["id"])
    except KeyError:
        raise HTTPException(404, "No game with that id.") from None


def move(game_id: str, me: dict, turn: dict) -> dict:
    owned(game_id, me)
    with store.lock(game_id):
        try:
            return store.play(game_id, turn, me["id"])
        except rules.BadMove as error:
            raise HTTPException(409, str(error)) from None


@app.post("/api/auth/register")
def register(body: Register, response: Response):
    me = accounts.register(body.email, body.username, body.password)
    set_cookie(response, accounts.start_session(me["id"]))
    return me


@app.post("/api/auth/login")
def login(body: Login, response: Response):
    me = accounts.login(body.email, body.password)
    set_cookie(response, accounts.start_session(me["id"]))
    return me


@app.post("/api/auth/logout")
def logout(request: Request, response: Response):
    accounts.end_session(request.cookies.get(COOKIE))
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@app.get("/api/auth/me")
def me(request: Request):
    found = accounts.player_for(request.cookies.get(COOKIE))
    return {**found, "stats": game.stats(found["id"])} if found else None


@app.post("/api/auth/forgot")
def forgot(body: Forgot, request: Request):
    accounts.forgot_password(body.email, app_url(request))
    return {"ok": True}


@app.post("/api/auth/reset")
def reset(body: Reset):
    accounts.reset_password(body.token, body.password)
    return {"ok": True}


@app.post("/api/account/username")
def change_username(body: Username, me: dict = Depends(player)):
    return accounts.change_username(me["id"], body.username)


@app.post("/api/account/password")
def change_password(body: Password, request: Request, me: dict = Depends(player)):
    accounts.change_password(me["id"], body.current, body.new, request.cookies.get(COOKIE))
    return {"ok": True}


@app.post("/api/games")
def new_game(me: dict = Depends(player)):
    return store.view(store.create(me["id"]), me["id"])


@app.get("/api/games/current")
def current_game(me: dict = Depends(player)):
    game_id = store.current(me["id"])
    return store.view(game_id, me["id"]) if game_id else None


@app.get("/api/games/{game_id}")
def one_game(game_id: str, me: dict = Depends(player)):
    owned(game_id, me)
    return store.view(game_id, me["id"])


@app.post("/api/games/{game_id}/ask")
def ask(game_id: str, line: Line, me: dict = Depends(player)):
    return move(game_id, me, {"action": "ask", "text": line.text})


@app.post("/api/games/{game_id}/guess")
def guess(game_id: str, line: Line, me: dict = Depends(player)):
    return move(game_id, me, {"action": "guess", "text": line.text})


@app.post("/api/games/{game_id}/hint")
def hint(game_id: str, me: dict = Depends(player)):
    return move(game_id, me, {"action": "hint"})


@app.get("/api/leaderboard")
def leaderboard():
    return game.leaderboard()


def mail_config(body: MailTest) -> dict:
    current = settings.mail_settings() or {}
    address = body.address.strip() or current.get("address", "")
    server, port = settings.mail_server(address)
    return {"address": address, "password": (body.password.replace(" ", "") or current.get("password", "")),
            "server": body.server.strip() or (current.get("server") if address == current.get("address") else "") or server,
            "port": body.port or (current.get("port") if address == current.get("address") else None) or port}


@app.get("/api/setup")
def setup_status(request: Request):
    localweb.only_local(request)
    found = settings.openai_settings()
    mail = settings.mail_settings()
    return {"needed": settings.needs_setup(), "practice": settings.is_fake(), "key": settings.masked(found["api_key"]),
            "model": found["model"], "email": mail["address"] if mail else "", "email_ready": mailer.ready(),
            "default_model": settings.DEFAULT_MODEL}


@app.post("/api/setup/test-key")
def setup_test_key(body: KeyTest, request: Request):
    localweb.only_local(request)
    key = body.key.strip() or settings.openai_settings()["api_key"]
    if not key:
        raise HTTPException(400, "Paste your OpenAI API key first.")
    problem = llm.test_key(key, body.model.strip() or settings.DEFAULT_MODEL)
    if problem:
        raise HTTPException(400, problem)
    return {"ok": True}


@app.post("/api/setup/test-email")
def setup_test_email(body: MailTest, request: Request):
    localweb.only_local(request)
    config = mail_config(body)
    if not config["address"] or not config["password"]:
        raise HTTPException(400, "Enter the email address and its app password.")
    if not config["server"]:
        raise HTTPException(400, "Unknown email provider. Open Other provider and enter the server and port.")
    try:
        mailer.deliver(config, config["address"], "Legend Guess test email",
                       "Your Legend Guess game can send password reset emails.")
    except mailer.MailError as error:
        raise HTTPException(400, str(error)) from None
    return {"ok": True}


@app.post("/api/setup/save")
def setup_save(body: SetupSave, request: Request):
    localweb.only_local(request)
    key = body.key.strip() or settings.openai_settings()["api_key"]
    model = body.model.strip() or settings.DEFAULT_MODEL
    if not key:
        raise HTTPException(400, "Your OpenAI API key is required.")
    if body.key.strip() or body.model.strip():
        problem = llm.test_key(key, model)
        if problem:
            raise HTTPException(400, problem)
    values = {"OPENAI_API_KEY": key, "OPENAI_MODEL": model}
    if body.skip_email:
        values.update({"MAIL_ADDRESS": "", "MAIL_APP_PASSWORD": "", "MAIL_SERVER": "", "MAIL_PORT": ""})
    elif body.address.strip():
        config = mail_config(body)
        values.update({"MAIL_ADDRESS": config["address"], "MAIL_APP_PASSWORD": config["password"],
                       "MAIL_SERVER": config["server"], "MAIL_PORT": str(config["port"] or "")})
    settings.save(values)
    return setup_status(request)


@app.get("/{path:path}", include_in_schema=False)
def page(path: str):
    if path.startswith("api/") or not WEB.is_dir():
        raise HTTPException(404, "Not found.")
    target = (WEB / path).resolve()
    if path and target.is_file() and WEB.resolve() in target.parents:
        return FileResponse(target)
    fallback = WEB / "200.html"
    return FileResponse(fallback if fallback.exists() else WEB / "index.html")


def main():
    parser = argparse.ArgumentParser(description="Legend Guess backend")
    parser.add_argument("--port", type=int, default=8401)
    localweb.run(app, parser.parse_args().port)


if __name__ == "__main__":
    main()

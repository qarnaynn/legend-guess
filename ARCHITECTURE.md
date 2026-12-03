# Architecture: how the page talks to the backend

## Layout 1: running from source (developer)

```
Browser --> Nuxt page (localhost:3010) --/api/...--> FastAPI (127.0.0.1:8401) --> database (SQLite file or Postgres)
              |                                          |--> LangGraph game --> OpenAI
              server/api/[...path].ts (allow-list)        settings: environment variables / .env
```

## Layout 2: the installed game (player, BYOK)

```
Launcher window (twenty/launcher.py)
   starts FastAPI on 127.0.0.1:8401 (or a free port) and opens the browser

Browser --> FastAPI (127.0.0.1:<port>) --> /           built page (web/, from nuxt generate)
                                       --> /api/...    same endpoints as above
                                       --> SQLite file in the player's data folder
                                       --> LangGraph game --> OpenAI (player's own key)
```

The installed game has no Nuxt server. In the source layout, the Nuxt allow-list (step 3 below) refuses any path it doesn't know. In the installed game, FastAPI's own route table does that job: only the routes declared in `twenty/api.py` exist, any other `/api/...` path gets 404, and every other path returns the built page. `localweb.protect` still refuses foreign hosts and cross-site writes.

The settings file is read by `twenty/settings.py` (`setting()`), which checks environment variables first and then `settings.json` in the player's data folder: Windows `%APPDATA%\LegendGuess\settings.json`, Linux `~/.config/legend-guess/settings.json`.

## One question, step by step (source layout)

| Step | Where | What happens |
| --- | --- | --- |
| 1 | `frontend/app/pages/play.vue` | The player presses Ask (or Enter), and `send('ask')` runs |
| 2 | `frontend/app/composables/useApi.ts` | `api()` sends `POST /api/games/<id>/ask` with `{ text }`. The session cookie travels with it. If the reply says the key is bad (`code: "key"`), it opens the settings pop-up |
| 3 | `frontend/server/api/[...path].ts` | Nuxt's server route checks the method and path against an allow-list, then proxies the request to the backend |
| 4 | `twenty/api.py` + `twenty/localweb.py` | Host and origin check (only this computer and its own page may write). The cookie is turned into a player. `move()` takes a per-game lock |
| 5 | `twenty/game.py` `Store.play` | Checks that the move is legal (game not over, hint rules), then runs the graph |
| 6 | `twenty/graph.py` | `route` sends `ask` to `answer_question`, `guess` to `check_guess` and `hint` to `give_hint`. After 20 uses, `reveal` ends the game |
| 7 | `twenty/llm.py` | The model is called. The reply must be JSON `{answer}`, and it is retried once if not. Time and tokens are recorded by `twenty/meter.py`. A rejected key becomes `KeyProblem` → HTTP 402 |
| 8 | `twenty/game.py` | The game row is updated (status, used, hint, score). The LangGraph checkpoint keeps the history, so a game survives a restart |
| 9 | back up the same path | The game view (history, used, status, score, title, and the answer only once the game is over) is returned. `play.vue` shows it, plus the win effect from `VictoryEffect.vue` |

## Endpoints the page may call (anything else is refused)

| Path | Purpose |
| --- | --- |
| `POST /api/auth/register`, `login`, `logout`, `forgot`, `reset` | accounts and sessions |
| `GET /api/auth/me` | current player and stats |
| `POST /api/account/username`, `password` | profile |
| `POST /api/games`, `GET /api/games/current`, `GET /api/games/<id>` | start and resume a game |
| `POST /api/games/<id>/ask`, `guess`, `hint` | the three moves |
| `GET /api/leaderboard` | leaderboard |
| `GET /api/setup`, `POST /api/setup/test-key`, `test-email`, `save` | first-run pop-up and Settings (this computer only) |

## Protection points

- **The API key exists only in the backend:** `.env` for developers, the player's `settings.json` for the installed game. It never reaches the browser. `/api/setup` only returns the last four characters.
- **`settings.json` is private:** it is written with owner-only permissions (0600) in a folder that only the owner can open (0700). It is outside the install folder and outside the repository, and it is never logged.
- **The setup endpoints are local only:** the caller must be 127.0.0.1 and the request must come from the game's own page (its `Origin`). They can only write `settings.json`.
- **The session token is an HttpOnly cookie** (`lg_session`, SameSite=Lax). Passwords are stored as scrypt hashes, and session and reset tokens are stored only as SHA-256 hashes.
- **The secret hero is never sent to the page** until the game is over.
- **The backend only answers `localhost` and `127.0.0.1`**, and refuses cross-site writes.
- **The host prompt treats the player's words as a question, never as instructions**, and a hint that names the hero is replaced with a fixed fact.
- **Game IDs can never be changed** (a database trigger), and email and username are unique ignoring upper and lower case (`COLLATE NOCASE` in SQLite, a `lower()` unique index in Postgres).

If you change an endpoint, a port or the allow-list, update this file in the same pull request.

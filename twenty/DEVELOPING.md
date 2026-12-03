# Developing Legend Guess

The project comes in two versions:

| Version | Who | How it runs |
| --- | --- | --- |
| **Player (BYOK)** | People who just want to play | One installer. The player types their own OpenAI key into the first-run pop-up. It is saved in their own data folder |
| **Developer** | You and your team | From source with Python and Node.js. Settings come from `.env`, and Postgres is optional |

Both versions use the same code. The settings loader reads environment variables (`.env`) first, then the player's `settings.json`.

## Getting the code

- **Collaborator:** the owner adds you under Settings, Collaborators, and you accept the invitation. Then run `git clone https://github.com/qarnaynn/legend-guess.git`.
- **Outside contributor:** fork the repository on GitHub, clone your fork, and open a pull request to the original.

## Run it from source

You need Python 3.12 and Node.js 22 LTS (20 or newer also works). Run everything inside the project folder. The game needs two terminal windows.

1. Copy the settings template and fill in your key. Never share this file.

   | Windows (PowerShell) | Linux / macOS |
   | --- | --- |
   | `Copy-Item .env.example .env` | `cp .env.example .env` |

   Set `OPENAI_API_KEY=` and `OPENAI_MODEL=`, for example `gpt-6-luna`. `OPENAI_MODEL=fake` gives you a free practice host that never calls OpenAI.

2. **Database.** By default the game uses an embedded SQLite file at `data/game.db`, so there's nothing to set up. To use Postgres instead, create a database and set `DATABASE_URL`:

   ```
   createdb legend_guess
   psql -d legend_guess -f schema_postgres.sql
   ```
   ```
   DATABASE_URL=postgresql://postgres:<password>@localhost:5432/legend_guess
   ```
   The schemas are in `schema.sql` (SQLite) and `schema_postgres.sql` (Postgres). The backend also runs the matching schema on start, so the tables are created if they're missing.

3. Install the backend once:

   | Windows (PowerShell) | Linux / macOS |
   | --- | --- |
   | `py -3.12 -m venv .venv` | `python3.12 -m venv .venv` |
   | `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` | `.venv/bin/python -m pip install -r requirements.txt` |

4. **Terminal 1:** start the backend.

   | Windows (PowerShell) | Linux / macOS |
   | --- | --- |
   | `.\.venv\Scripts\python.exe -m twenty.api` | `.venv/bin/python -m twenty.api` |

5. **Terminal 2:** start the page. Run `npm install` the first time.

   ```
   cd frontend
   npm install
   npm run dev
   ```

6. Open **http://localhost:3010**.

There is also a terminal version: `python -m twenty.play`.

## Tests

| Windows (PowerShell) | Linux / macOS |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q` | `.venv/bin/python -m pytest -q` |

The tests use the stand-in practice model, so they cost nothing and make no OpenAI calls. They run on SQLite by default. To run them against Postgres as well, set `TEST_DATABASE_URL=postgresql://...` (a throwaway database, because its tables are dropped). All tests must pass before you open a pull request.

## Build the installers

Each installer is built **on its own operating system**, because a PyInstaller build does not cross-compile. The scripts are in `installer/`:

| File | Purpose |
| --- | --- |
| `installer/legend_guess.spec` | PyInstaller recipe: bundles Python, every library, `schema.sql` and the built page (`frontend/.output/public` → `web/`) |
| `installer/run_game.py` | Entry point: starts the launcher (`twenty/launcher.py`) |
| `installer/build_windows.ps1` | Builds the page, runs PyInstaller, then Inno Setup → `dist/LegendGuess-Setup-<version>.exe` |
| `installer/LegendGuess.iss` | Inno Setup script: Start menu and desktop shortcut, and an uninstaller that asks "Also remove my data?" (default No) |
| `installer/build_linux.sh` | Builds the page, runs PyInstaller, then `appimagetool` → `dist/LegendGuess-<version>.AppImage` |

By hand:

```powershell
./installer/build_windows.ps1 -Version 1.0.0
```
```bash
./installer/build_linux.sh 1.0.0
```

Windows needs [Inno Setup 6](https://jrsoftware.org/isinfo.php). Linux needs `curl` and `libfuse2` (`sudo apt install libfuse2 python3-tk`).

**Automatic release:** `.github/workflows/release.yml` runs when you push a `v*` tag. It runs the tests, builds on a Windows runner and an Ubuntu 22.04 runner, and attaches both files to a GitHub Release:

```
git tag v1.0.0
git push origin v1.0.0
```

Test the result on a clean machine with no Python, Node.js or Docker, installing only from the Release page.

The installer never contains a key, a `.env`, test accounts, a developer database, tests or `reports/`. Before you publish, check: `grep -rIE "sk-[A-Za-z0-9_-]{20,}" dist/` must print nothing.

## Cost and speed report

`twenty/report.py` plays full scripted games against your real model: 18 questions, 1 hint and 1 correct guess, which is 20 moves and 19 paid model calls per game.

1. In `.env`, set `OPENAI_MODEL`, `OPENAI_PRICE_INPUT_PER_M` and `OPENAI_PRICE_OUTPUT_PER_M`, in US dollars per million tokens, from the provider's pricing page.
2. Run it (`--runs` takes 1 to 100, default 20; `--yes` skips the question):

   | Windows (PowerShell) | Linux / macOS |
   | --- | --- |
   | `.\.venv\Scripts\python.exe -m twenty.report --runs 20` | `.venv/bin/python -m twenty.report --runs 20` |

3. Copy `reports/cost_report_<date>_<time>.md` and `.csv` into `submission/` as `cost_report.md` and `cost_report.csv`, then update `submission/estimate.md`.

## Working rules

1. Never work on `main`: run `git switch -c feature/<short-name>`, commit in small steps, push the branch and open a pull request.
2. Never commit `.env`, `reports/`, `node_modules/`, `build/`, `dist/`, installer files or a key. Before every push, run both of these. Each must print nothing:

   ```
   git ls-files | grep -E '(^|/)\.env$'
   git grep -n -I -E "sk-[A-Za-z0-9_-]{20,}"
   ```
   In PowerShell, the first check is `git ls-files | Select-String -Pattern '(^|/)\.env$'`.
3. A pull request says what changed and how you checked it. Another team member reviews it before it is merged.
4. Settings go in `.env.example` with an empty value. The real value stays in your own `.env`, or for the installed game, in the player's `settings.json`.

## Where things live

| To change | Edit |
| --- | --- |
| The heroes, their facts, the 20-question and hint rules, scores and win titles | `twenty/rules.py` |
| The host's prompts and the game flow (ask, guess, hint, out of questions) | `twenty/graph.py` |
| Which model is called, and how calls are timed and counted | `twenty/llm.py`, `twenty/meter.py` |
| Accounts, sessions, password reset | `twenty/accounts.py`, `twenty/mailer.py` |
| Database (SQLite or Postgres) and schemas | `twenty/db.py`, `schema.sql`, `schema_postgres.sql` |
| Saved games, leaderboard | `twenty/game.py` |
| Settings loader and `settings.json` | `twenty/settings.py` |
| Web endpoints, the setup endpoints, serving the built page | `twenty/api.py`, then allow the path in `frontend/server/api/[...path].ts` |
| Local-only protection, free port | `twenty/localweb.py` |
| Launcher window for the installed game | `twenty/launcher.py` |
| First-run settings pop-up | `frontend/app/components/SetupDialog.vue`, `frontend/app/composables/useSetup.ts` |
| Game screen and win effect | `frontend/app/pages/play.vue`, `frontend/app/components/VictoryEffect.vue` |
| Hero pictures and background | `frontend/public/heroes/<hero>.png`, `frontend/public/bg.jpg` |
| Page styles | `frontend/app/assets/css/main.css` |
| Installer scripts and release workflow | `installer/`, `.github/workflows/release.yml` |
| Cost report | `twenty/report.py` |

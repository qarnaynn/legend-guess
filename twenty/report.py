import argparse
import csv
import statistics
import sys
import time
from datetime import datetime

from . import db
from . import game
from . import meter
from . import rules
from . import settings

QUESTIONS = [
    "Is it a marksman?", "Is it a tank?", "Is it a mage?", "Is it a fighter?", "Is it an assassin?",
    "Is it a support?", "Is it a man?", "Is it a woman?", "Does it use a sword?", "Does it use a gun?",
    "Does it use a bow?", "Does it use magic?", "Is it a robot?", "Is it an elf?", "Does it have cat ears?",
    "Does it heal allies?", "Is it from the Moniyan Empire?", "Is it very fast?",
]


def percentile(values: list[float], share: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, round(share * (len(ordered) - 1)))]


def summary(values: list[float]) -> dict:
    return {"average": statistics.fmean(values) if values else 0.0, "median": statistics.median(values) if values else 0.0,
            "p95": percentile(values, 0.95), "max": max(values, default=0.0)}


def cost(tokens_in: int, tokens_out: int, found: dict | None) -> float | None:
    if not found:
        return None
    return tokens_in / 1_000_000 * found["input"] + tokens_out / 1_000_000 * found["output"]


def play_one(store: game.Store, secret_id: str) -> dict:
    game_id = store.create(None, secret_id)
    moves = []
    with meter.recording() as calls:
        script = [{"action": "ask", "text": text} for text in QUESTIONS]
        script += [{"action": "hint"}, {"action": "guess", "text": rules.BY_ID[secret_id]["name"]}]
        for turn in script:
            started = time.perf_counter()
            view = store.play(game_id, turn)
            if turn["action"] != "guess":
                moves.append(time.perf_counter() - started)
    return {"secret": secret_id, "status": view["status"], "moves": moves, "calls": list(calls),
            "seconds": sum(moves) + 0.0}


def money(value: float | None) -> str:
    return "n/a" if value is None else f"${value:.6f}"


def write(results: list[dict], model: str, found: dict | None, folder) -> tuple:
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    folder.mkdir(parents=True, exist_ok=True)
    rows = []
    for number, result in enumerate(results, 1):
        tokens_in = sum(call["input"] for call in result["calls"])
        tokens_out = sum(call["output"] for call in result["calls"])
        rows.append({"game": number, "secret": result["secret"], "status": result["status"],
                     "game_seconds": round(result["seconds"], 3), "model_moves": len(result["moves"]),
                     "calls": len(result["calls"]), "retries": len(result["calls"]) - len(result["moves"]),
                     "input_tokens": tokens_in, "output_tokens": tokens_out,
                     "cost_usd": "" if found is None else round(cost(tokens_in, tokens_out, found), 6)})
    csv_path = folder / f"cost_report_{stamp}.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    games = summary([row["game_seconds"] for row in rows])
    moves = summary([value for result in results for value in result["moves"]])
    calls = summary([call["seconds"] for result in results for call in result["calls"]])
    costs = [row["cost_usd"] for row in rows if row["cost_usd"] != ""]
    spend = summary(costs) if costs else None
    line = lambda name, found_values, unit: (f"| {name} | {found_values['average']:.2f}{unit} | {found_values['median']:.2f}{unit} | "
                                             f"{found_values['p95']:.2f}{unit} | {found_values['max']:.2f}{unit} |")
    text = [
        "# Legend Guess cost and speed report", "",
        f"- Model: `{model}`", f"- Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}", f"- Games: {len(rows)}",
        f"- Script per game: {len(QUESTIONS)} questions, 1 hint, 1 correct guess ({len(QUESTIONS) + 2} moves)",
        f"- Prices (USD per million tokens): input {found['input'] if found else 'n/a'}, output {found['output'] if found else 'n/a'}",
        f"- Wins: {sum(row['status'] == 'won' for row in rows)} of {len(rows)}",
        f"- Token counts: {'counted locally with the o200k_base tokenizer (OpenAI sent no usage)' if any(call.get('estimated') for result in results for call in result['calls']) else 'reported by OpenAI'}", "",
        "## Latency", "", "| Measure | Average | Median | 95th percentile | Slowest |", "| --- | --- | --- | --- | --- |",
        line("Game (20 moves)", games, " s"), line("Model move", moves, " s"), line("Model call", calls, " s"), "",
        "## Tokens and calls", "", "| Per game | Average |", "| --- | --- |",
        f"| Calls | {statistics.fmean(row['calls'] for row in rows):.1f} |",
        f"| Input tokens | {statistics.fmean(row['input_tokens'] for row in rows):.0f} |",
        f"| Output tokens | {statistics.fmean(row['output_tokens'] for row in rows):.0f} |",
        f"| Retries | {statistics.fmean(row['retries'] for row in rows):.2f} |", "",
        "## Cost: one game", "", "| Average | Median | 95th percentile | Most expensive |", "| --- | --- | --- | --- |",
        (f"| {money(spend['average'])} | {money(spend['median'])} | {money(spend['p95'])} | {money(spend['max'])} |"
         if spend else "| n/a | n/a | n/a | n/a |"), "",
        f"100 games: {money(spend['average'] * 100) if spend else 'n/a'}. "
        f"1,000 games: {money(spend['average'] * 1000) if spend else 'n/a'}.", "",
    ]
    md_path = folder / f"cost_report_{stamp}.md"
    md_path.write_text("\n".join(text), encoding="utf-8")
    return md_path, csv_path


def main(argv=None):
    parser = argparse.ArgumentParser(description="Play scripted games against the real model and report cost and speed.")
    parser.add_argument("--runs", type=int, default=20)
    parser.add_argument("--yes", action="store_true")
    found = parser.parse_args(argv)
    if not 1 <= found.runs <= 100:
        parser.error("--runs must be 1 to 100")
    model = settings.openai_settings()["model"]
    if settings.needs_setup():
        sys.exit("Set OPENAI_API_KEY and OPENAI_MODEL in .env first.")
    paid = found.runs * (len(QUESTIONS) + 1)
    print(f"Model {model}: {found.runs} games, about {paid} paid model calls.")
    if settings.prices() is None:
        print("OPENAI_PRICE_INPUT_PER_M and OPENAI_PRICE_OUTPUT_PER_M are not set, so the cost table will say n/a.")
    if not found.yes and input("Continue? (y/n) ").strip().lower() not in ("y", "yes"):
        return
    db.connect(":memory:")
    store = game.Store(":memory:")
    results = []
    for number in range(found.runs):
        secret_id = rules.SECRETS[number % len(rules.SECRETS)]["id"]
        results.append(play_one(store, secret_id))
        print(f"  game {number + 1}/{found.runs}: {results[-1]['seconds']:.1f} s", flush=True)
    md_path, csv_path = write(results, model, settings.prices(), settings.ROOT / "reports")
    if any(call.get("estimated") for result in results for call in result["calls"]):
        print("Note: OpenAI sent no token counts, so tokens were counted locally with the o200k_base tokenizer.")
    print(f"Saved {md_path}\nSaved {csv_path}")


if __name__ == "__main__":
    main()

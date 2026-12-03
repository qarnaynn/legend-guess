from . import db
from . import game
from . import rules


def move(line: str) -> dict:
    lower = line.strip().lower()
    if lower == "hint":
        return {"action": "hint"}
    if lower.startswith("guess "):
        return {"action": "guess", "text": line.strip()[6:]}
    return {"action": "ask", "text": line}


def show(lines: list[dict]):
    for line in lines:
        if line["text"]:
            print(f"  You: {line['text']}")
        print(f"  Host: {line['reply']}")


def one_game(store: game.Store):
    game_id = store.create()
    view = store.view(game_id)
    print(f"\nI am thinking of something. Its category is: {view['category']}.")
    print("Ask a yes/no question, type 'guess <thing>', or 'hint' after 10 questions.")
    while view["status"] == "playing":
        left = view["max"] - view["used"]
        ready = "  (hint ready)" if view["hint_ready"] else ""
        line = input(f"[{left} left]{ready} > ")
        try:
            new = store.play(game_id, move(line))
        except rules.BadMove as error:
            print(f"  {error}")
            continue
        show(new["history"][len(view["history"]):])
        view = new
    print(f"{view['title']}!", "You won!" if view["status"] == "won" else "You lost.",
          f"The secret was {view['answer']}. Score: {view['score']}.")


def main():
    db.connect()
    store = game.Store()
    print("Legend Guess")
    try:
        while True:
            one_game(store)
            if input("\nPlay again? (y/n) ").strip().lower() not in ("y", "yes"):
                break
    except (KeyboardInterrupt, EOFError):
        print()
    print("Thanks for playing. Bye!")


if __name__ == "__main__":
    main()

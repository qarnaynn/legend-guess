import threading
import time
import urllib.request
import webbrowser

from . import localweb
from .api import app

PORT = 8401


def wait_until_up(url: str, seconds: float = 30) -> bool:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"{url}/api/setup", timeout=2):
                return True
        except OSError:
            time.sleep(0.3)
    return False


def window(url: str, stop):
    try:
        import tkinter
    except ImportError:
        return False
    try:
        root = tkinter.Tk()
    except tkinter.TclError:
        return False
    root.title("Legend Guess")
    root.geometry("380x170")
    root.resizable(False, False)
    tkinter.Label(root, text="Legend Guess is running", font=("Arial", 14, "bold")).pack(pady=(18, 4))
    tkinter.Label(root, text=url).pack()
    tkinter.Label(root, text="Close this window to stop the game.").pack(pady=4)
    tkinter.Button(root, text="Open the game", command=lambda: webbrowser.open(url)).pack(pady=6)
    root.protocol("WM_DELETE_WINDOW", lambda: (stop(), root.destroy()))
    root.mainloop()
    return True


def main():
    port = localweb.free_port(PORT)
    url = f"http://127.0.0.1:{port}"
    server = localweb.server(app, port)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    if wait_until_up(url):
        webbrowser.open(url)

    def stop():
        server.should_exit = True

    if not window(url, stop):
        print(f"Legend Guess is running at {url}. Close this window or press Ctrl+C to stop.", flush=True)
        try:
            while thread.is_alive():
                thread.join(0.5)
        except KeyboardInterrupt:
            stop()
    thread.join(5)


if __name__ == "__main__":
    main()

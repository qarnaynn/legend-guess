# Legend Guess

Legend Guess is a guessing game about Mobile Legends heroes. The game secretly picks one of 20 heroes, and an AI host answers your yes/no questions about it. You can ask about its role, weapon or looks, take one hint, and name the hero before your 20 questions run out. A quick win earns a Mobile Legends style title such as **SAVAGE** or **MANIAC**, and every win counts on the leaderboard.

![Win screen](docs/win.png)

## Download and play

1. **Download** the installer for your computer from the [Releases page](https://github.com/qarnaynn/legend-guess/releases/latest):
   - Windows 10 or 11: `LegendGuess-Setup-<version>.exe`
   - Linux (Ubuntu 22.04 or newer, Debian 12 or newer): `LegendGuess-<version>.AppImage`
2. **Run it.**
   - Windows: double-click the file and click Next, then Finish. If Windows shows "Windows protected your PC", click **More info**, then **Run anyway**. (The installer is not code-signed, so Windows doesn't recognise it.)
   - Linux: right-click the file, open Properties, turn on "Allow executing file as program", then double-click it. In a terminal, `chmod +x LegendGuess-*.AppImage` does the same.
3. **Open the game** from the Start menu or the desktop icon (Windows), or by double-clicking the AppImage (Linux). Your browser opens the game, and a small "Legend Guess is running" window appears. Closing that window stops the game.
4. **First time only:** paste your OpenAI API key and press **Test key**, then **Save and play**. Add an email address and its app password only if you want **Forgot password** to work. Otherwise press **Skip email**.
5. **Create an account and play.**

![First-run settings](docs/setup.png)

## Rules

- The host picks a secret Mobile Legends hero. Its role (tank, fighter, assassin, mage, marksman or support) is shown as the category.
- Type a yes/no question and press **Ask**. The host answers yes, no, sometimes or unclear.
- Type a hero name and press **Guess**. A wrong guess also uses up one of your 20 questions.
- After 10 questions you can take **one hint**, which also uses a question.
- You win by naming the hero. You lose when all 20 questions are used up, and then the hero is shown.
- Score for a win: 100 points, plus 10 points for each question left, plus 30 points if you didn't use the hint.
- Win titles: SAVAGE (3 questions or fewer), MANIAC (6 or fewer), TRIPLE KILL (10 or fewer), DOUBLE KILL (15 or fewer), otherwise VICTORY. Three wins in a row makes you LEGENDARY.

**Controls:** type in the box. **Enter** or **Ask** asks a question, and **Guess** names a hero. Everything else works with the mouse.

## Your key and what it costs

The game uses **your own OpenAI API key** (BYOK, Bring Your Own Key), and OpenAI charges your account for each game. In our measured run of 20 games with `gpt-6-luna`, one full game cost on average **$0.0006** (less than a tenth of a US cent), so 1,000 games cost about $0.60 (see [submission/estimate.md](submission/estimate.md)). Get a key at [platform.openai.com/api-keys](https://platform.openai.com/api-keys).

Your key stays on your computer. The page only ever shows the last four characters.

## Where your data lives

| System | Folder |
| --- | --- |
| Windows | `%APPDATA%\LegendGuess\` |
| Linux | `~/.config/legend-guess/` |

`settings.json` holds your key and email settings, readable only by you. `game.db` holds your accounts, games and leaderboard. Updating the game keeps both.

## Uninstall

- **Windows:** Settings, Apps, Legend Guess, Uninstall. The uninstaller asks "Also remove my data?". The default is No.
- **Linux:** delete the AppImage. To remove your data as well, delete `~/.config/legend-guess/`.

## Troubleshooting

| Problem | What to do |
| --- | --- |
| The page does not open | Look at the "Legend Guess is running" window and open the address it shows (for example `http://127.0.0.1:8401`) in your browser. |
| Key rejected | The settings pop-up opens with the reason. Check the key at platform.openai.com, and check that your account has credit. |
| Port in use | Nothing to do: the game picks another free port and opens the browser there. |
| I want to change my key | Click **Settings** in the top bar or on the login page. |
| Forgot password does nothing | Add your email and its app password in **Settings**, then press **Test email**. |

Developers: see [DEVELOPING.md](DEVELOPING.md) and [ARCHITECTURE.md](ARCHITECTURE.md).

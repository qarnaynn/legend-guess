# Legend Guess cost and speed report

- Model: `gpt-6-luna`
- Date: 2026-12-03 19:43
- Games: 20
- Script per game: 18 questions, 1 hint, 1 correct guess (20 moves)
- Prices (USD per million tokens): input 0.1, output 0.5
- Wins: 20 of 20
- Token counts: reported by OpenAI

## Latency

| Measure | Average | Median | 95th percentile | Slowest |
| --- | --- | --- | --- | --- |
| Game (20 moves) | 20.21 s | 19.74 s | 22.77 s | 23.30 s |
| Model move | 1.06 s | 0.97 s | 1.68 s | 3.79 s |
| Model call | 1.06 s | 0.97 s | 1.68 s | 3.78 s |

## Tokens and calls

| Per game | Average |
| --- | --- |
| Calls | 19.0 |
| Input tokens | 2732 |
| Output tokens | 644 |
| Retries | 0.00 |

## Cost: one game

| Average | Median | 95th percentile | Most expensive |
| --- | --- | --- | --- |
| $0.000595 | $0.000589 | $0.000700 | $0.000731 |

100 games: $0.059515. 1,000 games: $0.595150.

# Cost and latency estimate

- **Model:** gpt-6-luna
- **Date of run:** 3 December 2026
- **Games:** 20 (18 questions, 1 hint and 1 correct guess each, so 19 paid calls per game; 380 calls in total, no retries)
- **Prices used:** input $0.10 per million tokens, output $0.50 per million tokens (OpenAI's standard API price for gpt-6-luna)
- **Full results:** [cost_report.md](cost_report.md) and [cost_report.csv](cost_report.csv)

## Latency

The average AI response time per question is **1.06 s**, and the 95th percentile is **1.68 s**. The slowest single answer took 3.79 s. For a player, most answers arrive in about a second, which feels like the host is thinking briefly before it replies. Roughly one question in twenty takes closer to two seconds. A full 20-move game spends about 20 s in total waiting for the model, spread across the game.

## Cost

One game uses on average 2,732 input tokens and 644 output tokens.

| | Cost |
| --- | --- |
| One game (average) | $0.000595 |
| One game (95th percentile) | $0.000700 |
| 100 games | $0.0595 (about 6 US cents) |
| 1,000 games | $0.595 (about 60 US cents) |

Output tokens cost more than input here (about $0.00032 against $0.00027 per game), even though there are far fewer of them. That's because gpt-6-luna bills output at five times the input price.

## One idea to lower cost or latency

The host only needs to reply with a one-word answer such as `{"answer": "yes"}`, but each reply averages about 34 output tokens, most likely because gpt-6-luna reasons before it answers. Setting a low reasoning effort and capping the reply length (for example `max_tokens` of about 20) for the answer calls should cut output tokens by more than half. We would expect the cost per game to drop to roughly $0.0004 and the average response time to fall below 1 s. Prompt caching would not help much, because each prompt is only about 140 tokens, which is below the minimum length OpenAI caches.

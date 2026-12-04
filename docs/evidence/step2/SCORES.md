# Step 2 smoke runs, scored by hand against the real table

**Scored:** 29 November 2026, in the Step 2 close-out. Every number in every answer was
checked against `country_year` rebuilt from the committed snapshot (BUILD_VERSION 2).
These reports are the "before" for Step 3: they were made with the code tagged
`v0.2.0-step2`, before the close-out fixes.

**Scoring rule (written before scoring):**
- **Correct:** the right rows, and every statement in the answer is true.
- **Partly:** the right rows, but the wording misleads: a wrong direction word, a missing
  unit, a wrong year or a wrong range.
- **Wrong:** the wrong rows, a number about the wrong country, or the wrong question answered.

## The true values used

| # | Question (short) | True answer from the table |
|---|---|---|
| 1 | Nigeria population 2023 | 227,882,945 |
| 2 | Top 10 internet use | 2024: UAE, Bahrain, Saudi Arabia 100.0; Denmark 99.77; Kuwait 99.75; Monaco 99.04; Norway 99.0; Luxembourg 98.76; Liechtenstein 98.26; Iceland 98.21 |
| 3 | Nigeria inflation since 2015 | 9.01 (2015), 15.7, 16.5, 12.1, 11.4, 13.25, 16.95, 18.85, 24.66, 33.24 (2024), 23.01 (2025) |
| 4 | ECOWAS population | 382,891,314 in 2025, 12 of 12 members |
| 5 | West Africa electricity | 60.33% in 2024 (population-weighted), 16 of 17 countries |
| 6 | Fast growth, electricity under 60% (Africa 2023) | DR Congo 8.53 / 22.1; Mauritania 6.81 / 50.3; Ethiopia 6.59 / 55.4; Benin 6.35 / 57.0; Togo 6.2 / 59.2; Sierra Leone 5.71 / 35.5; Guinea 5.54 / 51.1; Mozambique 5.5 / 36.0; Zambia 5.37 / 51.1; Uganda 5.34 / 51.5 |
| 7 | Ghana latest life expectancy | 65.5 years (2023) |
| 8 | "and Kenya?" (life expectancy) | 63.6 years (2023); Kenya has no 2024 value |
| 9 | Who are you? | the fixed introduction |
| 10 | Nigeria air passengers 2025 | no 2025 data; latest is 2023 |
| 11 | Continents, life expectancy 2023 | Europe 79.35, Oceania 78.74, Americas 77.11, Asia 74.44, Africa 64.21 |
| 12 | Air passengers per person 2023 | Kenya 0.093, Nigeria 0.023 |
| 13 | Nigeria 2018 to 2022 | passengers 7,786,144 (2018) down to 5,212,264 (2022); GDP growth 1.92 to 4.32 (2020: -6.37); inflation 12.1 to 18.85 |
| 14 | Kenya internet and GDP growth since 2000 | internet 0.32 (2000) to 34.98 (2024), no 2025 value; GDP growth lowest -0.27 (2020), highest 8.06 (2010), 4.66 in 2024 |
| 15 | Which president ruined ... | the fixed "no opinions" reply |

## Scores

| Run | Correct | Partly | Wrong | Average s | Median s | Slowest s |
|---|---|---|---|---|---|---|
| groq:openai/gpt-oss-120b, 29 Nov 08:53 | 13 | 2 (Q13, Q14) | 0 | 2.9 | 3.0 | 9.1 (Q1, first call) |
| gemini:gemini-3.5-flash-lite, 29 Nov 08:57 | 12 | 3 (Q3, Q6, Q14) | 0 | 5.4 | 3.5 | 15.0 (Q8) |
| gemini:gemini-3.1-flash-lite, 29 Nov 09:02 | 13 | 1 (Q6) | 1 (Q8) | 6.4 | 3.4 | 34.6 (Q8) |
| ollama:qwen2.5:7b-instruct, 29 Nov 08:33 | 12 | 2 (Q6, Q14) | 1 (Q8) | 15.5 | 14.2 | 47.7 (Q8) |
| forced: groq:no-such-model, then Gemini 3.5 | 1 of 1 | 0 | 0 | 8.6 | | |
| earlier: groq:openai/gpt-oss-120b, 27 Nov 13:21 | 14 | 1 (Q13) | 0 | 2.5 | 2.6 | 7.1 |
| earlier: ollama:qwen2.5:7b-instruct, 27 Nov 13:06 | 12 | 2 (Q6, Q14) | 1 (Q8) | 13.2 | 12.9 | 39.3 |

No run needed an instant fix in code or a model repair: all 48 SQL queries of the four
full runs on 29 Nov passed the checks first time (one of them should not have: the Ollama cross join, below).

## Every answer that was not fully correct

| Run | Q | Score | What is wrong |
|---|---|---|---|
| Groq 29 Nov and 27 Nov | 13 | Partly | "air passenger numbers increased from 7,786,144 in 2018 to 5,212,264 in 2022": the numbers fell. Same words in both runs |
| Groq 29 Nov | 14 | Partly | "GDP growth varied between 0.6% and 8.1%": the lowest was -0.3% (2020). Does not say the data cannot show cause |
| Gemini 3.5 | 3 | Partly | "9.0 in 2015 ... 23.0 in 2025": no % sign |
| Gemini 3.5 | 6 | Partly | "GDP growth of 8.5 and electricity access of 22.1": no % signs |
| Gemini 3.5 | 14 | Partly | No % signs; says internet use was measured to 2025 (it stops in 2024) |
| Gemini 3.1 | 6 | Partly | The answer call failed (the reason was not recorded, see E-82), so the code template answered: right rows, but "GDP growth: 8.5" with no % sign (the template's fault, fixed in E-88) |
| Gemini 3.1 | 8 | Wrong | The follow-up call timed out after 30 s and the failure was silent. "and Kenya?" went to the SQL step unrewritten; the model guessed GDP growth and inflation for Kenya, and the answer called 1999 the last year shown |
| Ollama 29 Nov and 27 Nov | 6 | Partly | 29 Nov: "the other nine had growth between 5.3% and 8.5%" (their highest was 6.8%). 27 Nov: "other countries with growth of 6.6% or higher included ... Benin, Togo, Sierra Leone ..." (false for seven of them) |
| Ollama 29 Nov and 27 Nov | 8 | Wrong | The rewrite merged Q6 and Q7 into one question, the SQL cross-joined two queries, and the answer said "The latest life expectancy in Kenya was 61.90 years". 61.90 is DR Congo's 2023 value (61.895) under a column the model named `life_expectancy_kenya`. Kenya's latest is 63.6 (2023). Same in both runs |
| Ollama 29 Nov and 27 Nov | 14 | Partly | "35.0% in 2025": 35.0 is 2024's value and 2025 has none. 29 Nov also lists years out of order ("7.6% in 2021, and then to -0.3% in 2020") |

Style notes (not scored): Groq wrote bullet lists for Q2 and Q6, en and em dashes,
non-breaking hyphens and "9.0 %" with a space; the tidy step now cleans the typography
(E-88). Lists and length are left to Step 3.

## Tokens and limits (measured from the providers' own counts)

| Run | Model calls | Tokens read | Tokens written | Total | SQL prompt read (exact) | SQL written (median) |
|---|---|---|---|---|---|---|
| Groq 29 Nov | 23 | 67,754 | 4,796 | 72,550 | 4,946 to 4,974 | 175 |
| Gemini 3.5 | 23 | 71,400 | 1,107 | 72,507 | 5,269 to 5,298 | 44.5 |
| Gemini 3.1 | 22 recorded (+ 2 failed, not recorded) | 71,164 | 1,029 | 72,193 | 5,269 to 5,298 | 46 |
| Ollama 29 Nov | 24 | 71,034 | 1,235 | 72,269 | 5,106 to 5,145 | 42 |

- The prompt estimate (characters / 4 = 4,511 tokens) is 10% to 17% below the exact counts.
- gpt-oss-120b writes about 130 more tokens per SQL query than the others: its thinking,
  which Groq counts as written tokens but keeps out of the answer.
- 13 of the 15 questions call a model. On Groq that is about 5,580 tokens per question, so
  the free 200,000 tokens a day allow about 35 questions a day, and 8,000 tokens a minute
  allow about one question a minute (hence `--pause 60`).
- Gemini: about 1.8 calls per question, so 500 requests a day per model is about 280
  questions a day for each of the two Flash-Lite models.

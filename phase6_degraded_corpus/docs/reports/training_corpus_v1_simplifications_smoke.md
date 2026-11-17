# `training_corpus_v1` LLM simplifications smoke run

Run date: 17 November 2026. This was a smoke run of 200 English originals per
generator, not the full 30,000-row milestone. Both generators used the same
seed (`20261116`) and the same 200 canonical original IDs.

Models:

- Gemini: `gemini-3.8-flash`
- OpenAI: `gpt-5.4-mini-2026-03-17`

Prompt: `phase6_degraded_corpus/prompts/simplify_etr_v1.txt`

Prompt SHA-256: `fd233873c82b01d05332c1d369d7e45c9d46edc992b86aa039dc779f282f78b9`

## Status checks

Flagged responses remain in the JSONL output. No response was dropped.

| Generator | `ok` | Identical | More than 1.5× original | Total |
|---|---:|---:|---:|---:|
| Gemini | 194 | 3 | 3 | 200 |
| OpenAI | 191 | 9 | 0 | 200 |

There were no empty responses, quoted/preamble responses, or responses flagged
as a different language. Each file has 200 unique IDs, and the ID sets are
identical. The sample contains 76 rows with a human simplification.

## Usage and projected cost

The projection multiplies observed smoke usage by 150 (`30,000 / 200`). It is
an empirical projection for this prompt and sample, not a billing guarantee.
Gemini output billing includes candidate and thinking tokens.

| Generator | Smoke input | Smoke output | Projected 30K input | Projected 30K output | Smoke cost | Projected 30K cost |
|---|---:|---:|---:|---:|---:|---:|
| Gemini | 19,287 | 6,583 | 2,893,050 | 987,450 | $0.0392 | $5.87 |
| OpenAI | 18,687 | 9,607 | 2,803,050 | 1,441,050 | $0.0572 | $8.59 |
| **Both** | **37,974** | **16,190** | **5,696,100** | **2,428,500** | **$0.0964** | **$14.46** |

Costs use standard paid-tier prices current on the run date: Gemini 3.8 Flash
at $0.75 per million input tokens and $3.75 per million output tokens through
31 December 2026 ([Google pricing](https://ai.google.dev/gemini-api/docs/pricing/));
GPT-5.4 mini at $0.75 per million input tokens and $4.50 per million output
tokens ([OpenAI model pricing](https://developers.openai.com/api/docs/models/gpt-5.4-mini)).
Free-tier allowances, caching, batch discounts, tax, and regional uplifts are
not included.

## Length ratios

Ratios are whitespace-token count of simplification divided by whitespace-token
count of original.

| Generator | Minimum | Mean | Median | 95th percentile | Maximum |
|---|---:|---:|---:|---:|---:|
| Gemini | 0.650 | 0.982 | 1.000 | 1.284 | 1.769 |
| OpenAI | 0.611 | 0.990 | 1.000 | 1.158 | 1.500 |

## Side-by-side examples

These are the first 15 rows in deterministic seeded selection order. An em dash
means that the source row has no retained human simplification.

| # | Original | Gemini | GPT | Human (if any) |
|---:|---|---|---|---|
| 1 | MDRC’s trials took place in seven U.S. states and focused on everything from tax credits and welfare for needy families to child support programs. | MDRC conducted trials in seven U.S. states, focusing on child support programs, tax credits, and welfare for families in need. | MDRC’s trials took place in seven U.S. states and studied a range of issues, from tax credits and welfare for low-income families to child support programs. | — |
| 2 | The dzong is located on the hillside overlooking the village of Thruepang within the Nubi gewog village block in the district of Trongsa. | The fortress is on a hillside looking down on Thruepang village, in the Nubi gewog area of Trongsa district. | The dzong is on a hillside above the village of Thruepang in the Nubi gewog village block in Trongsa district. | — |
| 3 | [11][12] In 1994, he refused to allow American double agent Ali Mohammed to know which name and passport he would be traveling under, expressing concerns that Mohammed could be working with the American authorities. | In 1994, he refused to tell American double agent Ali Mohammed which name and passport he would use for travel, because he worried that Mohammed was working with American authorities. | In 1994, he refused to let American double agent Ali Mohammed know which name and passport he would use for travel, because he was worried Mohammed might be working with the American authorities. | — |
| 4 | Much like Oculus Social, vTime generates some character movement to make the avatars seem more life-like. | Like Oculus Social, vTime adds character movements to make avatars look more realistic. | Like Oculus Social, vTime adds some character movement to make the avatars seem more lifelike. | — |
| 5 | Prehistoric species of flamingo: | Ancient types of flamingos: | Ancient species of flamingo: | — |
| 6 | The town is mostly constituted of mud houses and small canals that supply water. | Most of the town consists of mud houses and small water canals. | The town is mostly made up of mud houses and small canals that supply water. | — |
| 7 | Inside that bar, another sign next to the cash register reminds bartenders that all fights "must be reported to the Wheat Ridge Police Department." | Inside the bar, another sign near the cash register reminds bartenders to report all fights to the Wheat Ridge Police Department. | Inside that bar, another sign next to the cash register reminds bartenders that all fights must be reported to the Wheat Ridge Police Department. | — |
| 8 | Using data from the National Hospital Discharge Survey (which doesn’t include out-of-hospital circumcisions, e.g. | Using data from the National Hospital Discharge Survey, which does not include circumcisions done outside of hospitals, such as | Using data from the National Hospital Discharge Survey, which does not include circumcisions done outside hospitals, for example. | — |
| 9 | The guidelines were issued just a week after a new campaign — Creationism In Schools Isn't Science, or CrISIS — petitioned the government to enforce its stated position on the teaching of creationism. | The guidelines were released only a week after a new group, Creationism In Schools Isn't Science (CrISIS), asked the government to enforce its official rules on teaching creationism. | The guidelines were issued just a week after a new campaign, Creationism In Schools Isn't Science, or CrISIS, asked the government to enforce its stated position on teaching creationism. | — |
| 10 | Galán was born on 29 September 1943 in the city of Bucaramanga, Santander, northeastern Colombia. | Galán was born on September 29, 1943, in Bucaramanga, a city in Santander in northeastern Colombia. | Galán was born on 29 September 1943 in Bucaramanga, Santander, in northeastern Colombia. | He was born in Bucaramanga, Santander, Colombia. |
| 11 | Wolfgang Amadeus Mozart (27 January 1756 - 5 December 1791), baptised as Johannes Chrysostomus Wolfgangus Theophilus Mozart, was a prolific and influential composer of the classical era. | Wolfgang Amadeus Mozart (27 January 1756 – 5 December 1791), who was baptized Johannes Chrysostomus Wolfgangus Theophilus Mozart, was a famous and productive composer of classical music. | Wolfgang Amadeus Mozart (27 January 1756 - 5 December 1791), baptised as Johannes Chrysostomus Wolfgangus Theophilus Mozart, was a very productive and influential composer of the Classical era. | — |
| 12 | Though not popular, herring roe is sold within many British supermarkets. | Herring eggs are not popular, but many British supermarkets still sell them. | Although it is not popular, herring roe is sold in many British supermarkets. | — |
| 13 | A motion seeking the president's impeachment was submitted late Friday to the Ukrainian parliament, where members of Yanukovych's faction defected in droves to the opposition side, quickly passing constitutional amendments that trimmed Yanukovych's powers. | Late Friday, a motion to impeach the president was submitted to the Ukrainian parliament, where many members of Yanukovych's party joined the opposition and quickly passed constitutional changes that reduced his powers. | A motion to impeach the president was submitted late Friday to the Ukrainian parliament, where many members of Yanukovych's faction switched to the opposition side and quickly passed constitutional changes that reduced Yanukovych's powers. | — |
| 14 | Gullfoss ("Golden Falls"; ) is a waterfall located in the canyon of the Hvítá river in southwest Iceland. | Gullfoss, which means "Golden Falls," is a waterfall in the canyon of the Hvítá River in southwest Iceland. | Gullfoss, which means Golden Falls, is a waterfall in the canyon of the Hvíta river in southwest Iceland. | Gulfoss is a waterfall in Iceland. |
| 15 | "I'm glad you can't find so much information about me," VfB Stuttgart defender Danny Collinge told BBC Sport. | VfB Stuttgart defender Danny Collinge told BBC Sport that he was glad there was not much information available about him. | I’m glad there isn’t so much information about me, VfB Stuttgart defender Danny Collinge told BBC Sport. | — |

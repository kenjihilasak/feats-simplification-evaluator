# `training_corpus_v1` prompt comparison

Run date: 17 November 2026. This comparison uses the same 200 English originals
for every cell (seed `20261116`). It compares the existing `v1` prompt at
temperature 0 with the zero-shot `v2_zs` and two-example `v2_fs` prompts at
requested temperature 0.7.

Models:

- Gemini: `gemini-3.8-flash`
- OpenAI: `gpt-5.4-mini-2026-03-17`

The six files each contain 200 unique IDs, and their ID sets are identical.
Gemini accepted temperature 0.7. The OpenAI model rejected the temperature
parameter, so the generator retried without it and records
`temperature_applied: false` in every OpenAI v2 row. It also records the
requested value, 0.7. No output was discarded.

## Prompts and few-shot examples

| Variant | Prompt SHA-256 | Requested temperature |
|---|---|---:|
| `v1` | `fd233873c82b01d05332c1d369d7e45c9d46edc992b86aa039dc779f282f78b9` | 0 |
| `v2_zs` | `073d5e258fa77fdc791993efd66519a82d297f42c59830bafcc08adc1879c3cc` | 0.7 |
| `v2_fs` | `9364ec84f594e43506a3c0e1a46ff58d9db9cbc9da8d5a0764cceb8a0b2a8f09` | 0.7 |

The few-shot file SHA-256 is
`0b3cae1a4e43ae48eab659773b620f9b7598b5a830f8548d6e86ad68af90c998`.
These were the two distinct ASSET originals in the strict Phase 2b file that
were absent from both `milestone_30k.jsonl` and `evaluation_originals_v3` under
the project's exact `strong_key` normalization. The first explains the abstract
term *transmitted* with the more concrete *carry* and changes passive to active
voice. The second mainly substitutes words and omits the detail *quintessential*.

| Role | Original | Human rewrite | Phase 2b pair |
|---|---|---|---|
| Term paraphrase / active voice | Only traits that help us survive and reproduce are transmitted. | We carry traits that help us survive and reproduce. | `pair:en:f423a40e7ead20de7bfd2eca68f4b236a06fa1e527691405ef739601bccc4e87` |
| Substitution / omission | The story of Tristan and Isolde is a quintessential romance of the Middle Ages and the Renaissance. | "Tristan and Isolde" is a romance of the Middle Ages and Renaissance. | `pair:en:ed4191d91683c0958a148202adb3d711ceef8b6a5d911d3767a407d6ced2a204` |

Both rows retain ASSET dataset revision, split, source-row, and reference-index
provenance in `simplify_etr_v2_examples.jsonl`.

## Automatic comparison

Status checks use the generator's existing conservative rules. The one empty
Gemini response was a valid filtered response with no candidate, so it is
retained and flagged rather than retried indefinitely.

| Variant | Generator | Identical | More than 1.5× | Empty | Preamble | Different language |
|---|---|---:|---:|---:|---:|---:|
| `v1` | Gemini | 3 | 3 | 0 | 0 | 0 |
| `v1` | OpenAI | 9 | 0 | 0 | 0 | 0 |
| `v2_zs` | Gemini | 2 | 11 | 1 | 1 | 0 |
| `v2_zs` | OpenAI | 1 | 2 | 0 | 0 | 0 |
| `v2_fs` | Gemini | 2 | 5 | 0 | 0 | 0 |
| `v2_fs` | OpenAI | 0 | 1 | 0 | 0 | 0 |

Length is whitespace-token count of output divided by that of the original.
Similarity is `difflib.SequenceMatcher` over case-folded word tokens. Percentiles
use linear interpolation.

| Variant | Generator | Length mean | Median | P5 | P95 | Similarity mean | Similarity > 0.9 |
|---|---|---:|---:|---:|---:|---:|---:|
| `v1` | Gemini | 0.982 | 1.000 | 0.764 | 1.252 | 0.636 | 4.5% |
| `v1` | OpenAI | 0.990 | 1.000 | 0.851 | 1.154 | 0.803 | 25.0% |
| `v2_zs` | Gemini | 1.061 | 1.037 | 0.667 | 1.474 | 0.474 | 2.0% |
| `v2_zs` | OpenAI | 1.004 | 1.000 | 0.703 | 1.303 | 0.646 | 4.0% |
| `v2_fs` | Gemini | 1.061 | 0.967 | 0.618 | 1.281 | 0.527 | 2.0% |
| `v2_fs` | OpenAI | 0.962 | 0.980 | 0.646 | 1.222 | 0.672 | 6.0% |

The split proxy is a larger terminal-punctuation sentence count than the
original. The explanation proxy is a newly added parenthetical, comma-delimited
appositive, or *which/that means*. The omission proxy is at least 20% fewer word
tokens after removing common English function words.

| Variant | Generator | Split proxy | Explanation proxy | Omission proxy |
|---|---|---:|---:|---:|
| `v1` | Gemini | 0.0% | 4.0% | 9.0% |
| `v1` | OpenAI | 0.0% | 1.5% | 4.0% |
| `v2_zs` | Gemini | 2.0% | 2.5% | 21.5% |
| `v2_zs` | OpenAI | 1.5% | 2.5% | 17.5% |
| `v2_fs` | Gemini | 3.0% | 2.5% | 28.0% |
| `v2_fs` | OpenAI | 0.0% | 2.5% | 16.5% |

The v2 prompts cause substantially more rewriting and omission. Few-shot
Gemini splits slightly more often than zero-shot Gemini, but the examples do
not produce a clear explanation gain under this proxy. OpenAI v2 remains more
conservative than Gemini v2, although much less conservative than OpenAI v1.

## Usage and projected cost

The projection multiplies the observed 200-row usage by 50. It uses standard
paid-tier rates current on the run date: Gemini 3.8 Flash at $0.75 per million
input tokens and $3.75 per million output tokens, including thinking tokens,
through 31 December 2026 ([Google pricing](https://ai.google.dev/gemini-api/docs/pricing/));
and GPT-5.4 mini at $0.75 per million input tokens and $4.50 per million output
tokens ([OpenAI model pricing](https://developers.openai.com/api/docs/models/gpt-5.4-mini)).
Free-tier allowances, caching, batch discounts, tax, and regional uplifts are
not included.

| Variant | Generator | Smoke input | Smoke output | Projected 10K input | Projected 10K output | Projected 10K cost |
|---|---|---:|---:|---:|---:|---:|
| `v1` | Gemini | 19,287 | 6,583 | 964,350 | 329,150 | $1.96 |
| `v1` | OpenAI | 18,687 | 9,607 | 934,350 | 480,350 | $2.86 |
| `v1` | **Both** | **37,974** | **16,190** | **1,898,700** | **809,500** | **$4.82** |
| `v2_zs` | Gemini | 48,687 | 12,365 | 2,434,350 | 618,250 | $4.14 |
| `v2_zs` | OpenAI | 46,087 | 14,918 | 2,304,350 | 745,900 | $5.08 |
| `v2_zs` | **Both** | **94,774** | **27,283** | **4,738,700** | **1,364,150** | **$9.23** |
| `v2_fs` | Gemini | 63,487 | 18,136 | 3,174,350 | 906,800 | $5.78 |
| `v2_fs` | OpenAI | 59,887 | 14,164 | 2,994,350 | 708,200 | $5.43 |
| `v2_fs` | **Both** | **123,374** | **32,300** | **6,168,700** | **1,615,000** | **$11.21** |

## Side-by-side examples

The same 12 IDs appear in both generator tables. Rows 1–3 are the three
shortest originals in the sample and directly test “change as little as
possible”; the remaining rows emphasize visible differences among variants.
`*(empty)*` is the retained filtered Gemini response.

### Gemini

| # | Original | `v1` | `v2_zs` | `v2_fs` |
|---:|---|---|---|---|
| 1 | Dismissal from Ballets Russes | Being fired from the Ballets Russes | Losing their job at the Ballets Russes dance company | Fired from the Ballets Russes dance company |
| 2 | Prehistoric species of flamingo: | Ancient types of flamingos: | Types of flamingos from ancient times: | Flamingos from prehistoric times: |
| 3 | Komodo dragons also occasionally attack humans. | Komodo dragons also sometimes attack humans. | Komodo dragons sometimes attack people too. | Komodo dragons sometimes attack humans too. |
| 4 | In a career lasting more than 60 years, he appeared in character roles, often portraying criminals or villains early in his career and professional men in later years. | During his more than 60-year career, he acted in character roles, often playing criminals or villains when he was young and professional men in his later years. | He worked as an actor for more than 60 years. Early in his career, he often played criminals or bad people. Later in his life, he usually played professionals, like doctors or lawyers. *Correction based on guidelines: do not add facts not in the sentence (like "doctors or lawyers", or "actor" although implied).* Revised strictly adhering to facts: He worked for more than 60 years. Early in his career, he often played criminals or bad people. Later, he played professional men. | He was an actor for more than 60 years. Early in his career, he often played criminals or bad people. Later in life, he often played professionals like doctors or lawyers. -> *Wait, do not add facts not in the sentence (like doctors or lawyers).* Let's simplify strictly: He acted for more than 60 years. Early in his career, he often played criminals and villains. Later, he played professional men. Or: He was an actor for more than 60 years. Early in his career, he often played criminals and bad guys. Later, he played professional men. Let's check B1 vocabulary: "villains" -> "bad characters" / "bad guys" / "villains" (villain might be B2, but "criminals or villains" -> "criminals and villains" or "criminals"). "He worked as an actor for more than 60 years. Early in his career, he often played criminals and villains. In later years, he played professional men." "He was an actor for more than 60 years. Early in his career, he often played criminals or bad people. In later years, he played professional men." Keep it simple, natural, clear, B1 level. "He worked as an actor for more than 60 years. Early in his career, he often played criminals or villains. Later, he played professional men." "villain" is B1/B2, but "criminals or bad characters" is very clear. Or just keep "criminals or villains" if simple enough, or simplify to "criminals and bad people". Wait, strategy: "replace difficult or rare words with common words". "portraying" -> "playing" "appeared in character roles" -> "acted" / "played different characters" Let's refine: He worked as an actor for more than 60 years. Early in his career, he often played criminals or bad characters. Later in his life, he played professional men. He worked as an actor for more than 60 years. Early in his career, he often played criminals or bad characters. In his later years, he played professional men. |
| 5 | Though not popular, herring roe is sold within many British supermarkets. | Herring eggs are not popular, but many British supermarkets still sell them. | Many British supermarkets sell herring roe (fish eggs), but it is not very popular. | Many British supermarkets sell herring roe (fish eggs), but it is not popular. |
| 6 | Well, in my world we call it pedophilia. | Well, where I come from, we call it pedophilia. | *(empty)* | Where I come from, we call it pedophilia, which means being sexually attracted to children. |
| 7 | With echoes of the mass migration of Iraqi Christians, who faced violence and threats during the Iraq War, Afghan Sikhs and Hindus with the means rushed to find asylum elsewhere as the still-wobbly government in Kabul has struggled to protect one of the few religious minorities left in the country. | Much like Iraqi Christians who fled violence during the Iraq War, Afghan Sikhs and Hindus who could afford it quickly sought refuge in other countries because Afghanistan's weak government could not protect its remaining religious minorities. | Many Afghan Sikhs and Hindus are leaving their country to find safety. The weak government in Kabul cannot protect these small religious groups. This is similar to the Iraq War, when many Iraqi Christians had to escape violence and threats. | Like Iraqi Christians during the Iraq War, many Afghan Sikhs and Hindus have fled their country. The weak government in Kabul cannot protect them, so those with enough money are trying to find safety in other countries. |
| 8 | The 1, 2, 5 and 10 hryvnia banknotes will continue to be legal tender alongside its equivalent coins in general circulation, while being withdrawn from circulation from repeated use in commerce. | The 1, 2, 5, and 10 hryvnia banknotes will remain valid to use alongside their equivalent coins, but they are being taken out of circulation. | People can still use 1, 2, 5, and 10 hryvnia banknotes to pay for things, just like the coins of the same value. However, banks are slowly taking these paper notes out of use. | People can still use the 1, 2, 5, and 10 hryvnia banknotes and coins to pay for things. However, banks are slowly taking these banknotes out of use. |
| 9 | The French "lieue" – at different times – existed in several variants: 10,000, 12,000, 13,200 and 14,400 French feet, about 3.25 to . | At different times, the French "lieue" had several versions: 10,000, 12,000, 13,200, and 14,400 French feet, which was about 3.25 to . | The "lieue" was an old French unit to measure distance. Over time, it had different lengths: 10,000, 12,000, 13,200, and 14,400 French feet. | The old French unit of distance, the "lieue", had different lengths over time. It was measured as 10,000, 12,000, 13,200, or 14,400 French feet. |
| 10 | If, as now seems likely, Obama emerges as president-elect, he will assume central responsibility for pursuing the national and international interests of the American ruling class. | If Obama wins the election, as now seems likely, he will take on the main responsibility for serving the domestic and global interests of the American ruling class. | Barack Obama will probably win the election for US president. If he wins, his main job will be to protect the interests of America's most powerful leaders at home and around the world. | If Obama wins the election, he will be responsible for supporting the interests of the powerful people who lead America, both at home and abroad. |
| 11 | Downwind of islands, bands of showers and thunderstorms can develop due to low level wind convergence downwind of the island edges. | Lines of rain and thunderstorms can form downwind of islands because low-level winds meet past the edges of the land. | Rain and thunderstorms can form behind islands. This happens because winds meet as they blow past the edges of the island. | Winds passing around an island can meet on the other side. This can cause rain and thunderstorms to form there. |
| 12 | For example, a noted scholar and specialist on Trotsky's social and political thought, after citing a passage in which Trotsky expounds the basic elements of dialectical materialism, asks with evident exasperation: "What, however, did all this have to do with the study of society and the formulation of Marxist revolutionary policy and strategy? | For example, a well-known expert on Trotsky's social and political ideas quoted a passage where Trotsky explains the basics of dialectical materialism, and then asked in clear frustration how any of it related to studying society or creating Marxist revolutionary policies and strategies. | For example, an expert on the thinker Leon Trotsky quoted his ideas about philosophy. Then, the expert asked with clear frustration how these ideas actually helped people study society or plan a revolution. | For example, a well-known expert on the thinker Leon Trotsky quoted one of his texts. In this text, Trotsky explained a complex philosophy called dialectical materialism. The expert then asked in frustration how this philosophy was useful for understanding society or planning a revolution. |

### OpenAI

| # | Original | `v1` | `v2_zs` | `v2_fs` |
|---:|---|---|---|---|
| 1 | Dismissal from Ballets Russes | Being dismissed from the Ballets Russes | Being fired from Ballets Russes | Fired from Ballets Russes |
| 2 | Prehistoric species of flamingo: | Ancient species of flamingo: | Prehistoric flamingo species: | Prehistoric flamingo species: |
| 3 | Komodo dragons also occasionally attack humans. | Komodo dragons also sometimes attack people. | Komodo dragons sometimes attack people. | Komodo dragons sometimes attack people. |
| 4 | In a career lasting more than 60 years, he appeared in character roles, often portraying criminals or villains early in his career and professional men in later years. | Over a career lasting more than 60 years, he played character roles, often as criminals or villains early on and as professional men later in life. | During a career that lasted more than 60 years, he played many character roles. Early in his career, he often played criminals or villains. Later, he often played professional men. | Over a career of more than 60 years, he played character roles. Early in his career, he often played criminals or villains. Later, he played professional men. |
| 5 | Though not popular, herring roe is sold within many British supermarkets. | Although it is not popular, herring roe is sold in many British supermarkets. | Herring roe is not very popular, but it is sold in many supermarkets in Britain. | Although it is not popular, herring roe is sold in many British supermarkets. |
| 6 | Well, in my world we call it pedophilia. | Well, in my world, we call it pedophilia. | In my world, we call it pedophilia. This means an adult is sexually interested in children. | We call it pedophilia. |
| 7 | With echoes of the mass migration of Iraqi Christians, who faced violence and threats during the Iraq War, Afghan Sikhs and Hindus with the means rushed to find asylum elsewhere as the still-wobbly government in Kabul has struggled to protect one of the few religious minorities left in the country. | Echoing the mass migration of Iraqi Christians who faced violence and threats during the Iraq War, Afghan Sikhs and Hindus with the means quickly sought asylum elsewhere as the unstable government in Kabul struggled to protect one of the few religious minorities left in the country. | Because Iraqi Christians had to leave their country during the Iraq War, some Afghan Sikhs and Hindus who could afford it also hurried to find safety in another country. They left because the government in Kabul was weak and could not protect one of the few religious groups still left in the country. | Like many Iraqi Christians who fled violence and threats during the Iraq War, Afghan Sikhs and Hindus who could afford to do so quickly looked for safety in another country. The weak government in Kabul has had trouble protecting one of the few religious groups left in the country. |
| 8 | The 1, 2, 5 and 10 hryvnia banknotes will continue to be legal tender alongside its equivalent coins in general circulation, while being withdrawn from circulation from repeated use in commerce. | The 1, 2, 5, and 10 hryvnia banknotes will remain legal tender alongside the equivalent coins in general circulation, but they will be withdrawn from circulation because they are used repeatedly in commerce. | The 1, 2, 5 and 10 hryvnia banknotes will still be valid money, together with the same-value coins, in everyday use. But they will be slowly taken out of circulation because they are used many times in business. | The 1, 2, 5, and 10 hryvnia banknotes will still be legal money, along with the matching coins in everyday use, even though they are being taken out of use because they are used often in trade. |
| 9 | The French "lieue" – at different times – existed in several variants: 10,000, 12,000, 13,200 and 14,400 French feet, about 3.25 to . | At different times, the French lieue existed in several versions: 10,000, 12,000, 13,200, and 14,400 French feet, or about 3.25 to . | The French lieue was used in different forms. At different times, it was equal to 10,000, 12,000, 13,200, or 14,400 French feet, about 3.25 to . | The French lieue had several versions at different times. It was 10,000, 12,000, 13,200, or 14,400 French feet long, about 3.25 to . |
| 10 | If, as now seems likely, Obama emerges as president-elect, he will assume central responsibility for pursuing the national and international interests of the American ruling class. | If, as now seems likely, Obama becomes president-elect, he will take central responsibility for advancing the national and international interests of the American ruling class. | If Obama is elected president, as now seems likely, he will become mainly responsible for protecting the interests of the people in power in the United States and abroad. | If Obama becomes president-elect, as now seems likely, he will be mainly responsible for pursuing the interests of the American ruling class in the United States and other countries. |
| 11 | Downwind of islands, bands of showers and thunderstorms can develop due to low level wind convergence downwind of the island edges. | On the downwind side of islands, bands of showers and thunderstorms can form because low-level winds come together near the island edges. | On the side of islands where the wind blows to, rows of showers and thunderstorms can form. This happens when winds near the ground come together near the edges of the island. | On the side of the islands where the wind blows, groups of rain showers and thunderstorms can form because low-level winds come together near the island edges. |
| 12 | For example, a noted scholar and specialist on Trotsky's social and political thought, after citing a passage in which Trotsky expounds the basic elements of dialectical materialism, asks with evident exasperation: "What, however, did all this have to do with the study of society and the formulation of Marxist revolutionary policy and strategy? | For example, a well-known scholar and expert on Trotsky’s social and political thought, after quoting a passage in which Trotsky explains the basic ideas of dialectical materialism, asks in clear frustration: What did all this have to do with studying society and with forming Marxist revolutionary policy and strategy? | For example, one expert on Trotsky’s social and political ideas quotes a passage in which Trotsky explains the basic ideas of dialectical materialism. The expert then asks, in clear frustration: What did all this have to do with studying society and with making Marxist revolutionary policy and strategy? | For example, a scholar who studied Trotsky’s social and political ideas quoted a passage where Trotsky explained dialectical materialism. Then the scholar asked, in clear frustration, What did all this have to do with the study of society and with Marxist revolutionary policy and strategy? |

## Assessment

The v2 prompts successfully elicit a broader range of simplification strategies,
especially omission and occasional splitting, but they are not a clean upgrade
on this smoke sample. They roughly double projected zero-shot cost and more than
double few-shot cost, reduce similarity sharply, and increase overlong outputs.
Gemini also exposed internal revision text in some responses; the prefix-based
preamble check does not capture all such mid-response commentary, as row 4
shows. The few-shot prompt reduces Gemini's `>1.5×` count from 11 to 5 but does
not eliminate that failure mode. The current evidence favors retaining `v1` as
the production default while refining and retesting v2 output discipline.

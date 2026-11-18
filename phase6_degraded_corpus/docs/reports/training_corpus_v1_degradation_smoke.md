# Training corpus v1: positive filter and degradation smoke

English smoke run, 200 seeded train originals with all three positive sources (600 positive pairs). Checker thresholds and model revisions are the selected Phase 6 methodology values.

## Positive filter

### Counts

| Source | Prepared | Kept | Dropped: status/empty | Dropped: forward NLI |
|---|---:|---:|---:|---:|
| human | 3,543 | 3,543 | 0 | 0 |
| gemini | 9,625 | 8,927 | 375 | 698 |
| openai | 9,779 | 9,584 | 221 | 195 |

Human rows are retained even when flagged: **1,847/3,543 (52.1%)** fell below forward entailment 0.5. Backward entailment is logged but never gates a positive.

### Known meaning errors

| Example | Source | Forward entailment | NLI caught? |
|---|---|---:|---|
| CrISIS / creationism | gemini | 0.978 | no |
| Obama / ruling class | gemini | 0.878 | no |
| Rice / security | gemini | 0.983 | no |
| Your Anon News | gemini | 0.985 | no |

### Twenty dropped LLM examples

| Source | ID | Forward entailment | Simplification |
|---|---|---:|---|
| gemini | `fa911990300c` | 0.000 | It sits on top of the North Pole. It touches North America, Scandinavia, and Asia. |
| gemini | `d91c6e522c1a` | 0.000 | His coworkers in foreign policy wanted to bully the Russians by showing off the atomic bomb. |
| gemini | `9b779329be0e` | 0.000 | Ed Stewart (1941 to 2016) was a well-known English radio and television broadcaster. |
| gemini | `14ffa185c55c` | 0.000 | She said it would make Europe much weaker if gas supplies stopped. This is a big risk for countries like Poland. |
| openai | `4555db3b757f` | 0.001 | A sound effect is a sound made or changed by people. It is used to make films, TV shows, live shows, animation, video games, music, and other media more clear or more interesting. |
| gemini | `c146c6a280d6` | 0.001 | Mandy Rice-Davies was a model and dancer from Wales. She was famous for her part in the Profumo affair in 1963. This big political scandal caused the British government to lose power. |
| gemini | `e4e18dfc2e01` | 0.001 | The fox has a compact body, short legs, and short ears. This helps it stay warm. |
| openai | `3ac5e3cf16d9` | 0.001 | Frances Evelyn Bay, born Goffman, was a Canadian-American actress who played many small roles. |
| gemini | `90805bf56144` | 0.001 | He played well last night, but he still needs medical treatment. |
| gemini | `fbaeab6b7f44` | 0.001 | The American bullfrog is a large type of frog. |
| gemini | `9cdb0d134e02` | 0.001 | Telephone cables went through the tunnels, down the cliff, and under the harbour to guns on the other side. |
| gemini | `88c98bc2eaae` | 0.001 | Starting in mid-April, the water at Diamond Valley Lake will drop. It will be too low to use the boat ramp at the East Marina. |
| gemini | `a447f137d8a6` | 0.001 | Timothy J. McCarthy was a Secret Service agent. He protected President Ronald Reagan during an assassination attempt on March 30, 1981. McCarthy was very brave and was shot while saving the president. |
| gemini | `3784466f420a` | 0.001 | We took a taxi to the old part of Toulon for 25 Euros. It was faster than the bus, so we were in a hurry. |
| openai | `fc12c3f4ec71` | 0.001 | Her bag was sent to Hawaii by mistake. The airline sent it back to her the next day. |
| gemini | `6d7d295b213a` | 0.001 | I am always too busy. Because of this, my show Zero Punctuation cannot review new games while they are happening. |
| gemini | `3d6281330ae9` | 0.001 | Luigi wants more recognition for Kilpin. He is working to move Kilpin to the Famedio, a famous cemetery, next to Giuseppe Meazza. |
| gemini | `e818999c717d` | 0.001 | The movie Angela's Ashes came out in 1999. It is based on a book about the author Frank McCourt's life. |
| gemini | `b19e43f17b30` | 0.001 | The Quba Mosque is an important mosque. It is located in the village of Quba, near the city of Medina in Saudi Arabia. |
| gemini | `d65b508fb2d5` | 0.001 | The name Thrym was announced in a science report called IAU Circular 8177. |

### Ten near-threshold kept LLM examples

| Source | ID | Forward entailment | Simplification |
|---|---|---:|---|
| gemini | `6fdd3573877b` | 0.500 | Tarbes is a town near the mountains. It is in the Adour river valley. |
| gemini | `389c4dfb1671` | 0.501 | Geoffrey Chaucer wrote The Canterbury Tales between 1387 and 1400. It is a famous book with 24 stories. |
| openai | `914f0bcbb66b` | 0.502 | Washington law, passed in 1923, says the flag has dark green cloth and the state seal in the middle. |
| gemini | `a1bb79257f95` | 0.502 | Karen Akers was born on October 13, 1945. She is an American actress and singer. She has performed in Broadway shows, films, and small music shows. |
| gemini | `839f606c46e3` | 0.503 | She was angry about the situation. But she was glad the Labor Party made sure the new law was discussed. |
| gemini | `2b69d02fd997` | 0.505 | Hydra, Nix, and Charon are all grey. Pluto is red. |
| gemini | `2ff5c671fba1` | 0.516 | In 1997, a writer named Ignacio Ramonet wrote an article called "Disarming the markets". He brought back the discussion about the Tobin tax, which is a tax on money trades. |
| gemini | `9d39f8175678` | 0.516 | You must win at least one district to win a state. Because of this, the winner will always get at least 3 out of 5 votes. |
| openai | `729a56e31d88` | 0.516 | Also, the two of us could afford to publish something online without much risk and see what happened. |
| gemini | `6bbcb50820ca` | 0.516 | Lee paid $1,500 to get out of jail. Lee must go to court on Friday. |

## Degradation results

COMP and SYNT are **missing**: Phase 6 has no selected method for either axis, so this task deliberately generated neither.

Eligibility is strategy evidence in the clean positive. For MEANING and FLUENCY every pair is eligible; rule axes require aligned evidence; MOD and ILLOC require their structural hosts. “Groups” counts positive pairs with at least one accepted degraded level.

| Axis | Source | Eligible pairs | Groups produced | Check/selection pass | Rows by level |
|---|---|---:|---:|---:|---|
| MEANING | human | 200 | 183 | 91.5% | clean=200, contradiction=65, major_loss=67, mild_loss=158, neutral_trim=14 |
| MEANING | gemini | 200 | 197 | 98.5% | clean=200, contradiction=64, major_loss=152, mild_loss=168, neutral_trim=11 |
| MEANING | openai | 200 | 192 | 96.0% | clean=200, contradiction=64, major_loss=140, mild_loss=172, neutral_trim=27 |
| FLUENCY | human | 200 | 188 | 94.0% | also_trim=14, clean=188, major=277, minor=150, severe=103 |
| FLUENCY | gemini | 200 | 197 | 98.5% | also_trim=11, clean=197, major=315, minor=178, severe=135 |
| FLUENCY | openai | 200 | 198 | 99.0% | also_trim=27, clean=198, major=308, minor=164, severe=134 |
| OMIT | human | 12 | 8 | 66.7% | clean=8, major=8 |
| OMIT | gemini | 8 | 4 | 50.0% | clean=4, major=4 |
| OMIT | openai | 5 | 0 | 0.0% | — |
| SYN | human | 6 | 6 | 100.0% | clean=6, major=6 |
| SYN | gemini | 7 | 5 | 71.4% | clean=5, major=5 |
| SYN | openai | 9 | 5 | 55.6% | clean=5, major=5 |
| EXPL | human | 3 | 3 | 100.0% | clean=3, major=3 |
| EXPL | gemini | 0 | 0 | 0.0% | — |
| EXPL | openai | 0 | 0 | 0.0% | — |
| MOD | human | 37 | 15 | 40.5% | clean=15, major=15, mild=15 |
| MOD | gemini | 98 | 55 | 56.1% | clean=55, major=55, mild=55 |
| MOD | openai | 106 | 54 | 50.9% | clean=54, major=54, mild=54 |
| ILLOC | human | 0 | 0 | 0.0% | — |
| ILLOC | gemini | 7 | 7 | 100.0% | clean=7, direct_control=3, indirect=7 |
| ILLOC | openai | 3 | 1 | 33.3% | clean=1, indirect=1 |

## Examples

### MEANING

| Source | Original | Positive | Accepted levels |
|---|---|---|---|
| human | Tullio De Mauro (31 March 1932 – 5 January 2017) was an Italian linguist, a professor emeritus of general linguistics at the Faculty of Humanities of the University of Rome "La Sa… | Tullio De Mauro (31 March 1932 – 5 January 2017) was an Italian linguist and politician. He was also a professor of general linguistics at the Faculty of Humanities of the Univers… | **clean (1)**: Tullio De Mauro (31 March 1932 – 5 January 2017) was an Italian linguist and politician. He was also a professor of general linguistics at the Faculty of Humanities of the Univers…<br>**neutral_trim (1)**: Tullio De Mauro (31 March 1932 – 5 January 2017) was an Italian linguist and politician. He was a professor of general linguistics at the Faculty of Humanities of the University o…<br>**mild_loss (0.67)**: Tullio De Mauro (31 March 1932 – 5 January 2017) was an Italian linguist and politician. He was also a professor of general linguistics at the Faculty of Humanities of the Univers…<br>**major_loss (0.33)**: Tullio De Mauro (31 March 1932 – 5 January 2017) was an Italian linguist and politician. De Mauro died on 5 January 2017 in Rome at the age of 84. |
| gemini | John Graham McVie (born 26 November 1945) is a British bass guitarist, best known as a member of the rock bands John Mayall & the Bluesbreakers from 1964 to 1967 and Fleetwood Mac… | John McVie was born on November 26, 1945. He is a British bass guitar player. He is famous for playing in two rock bands: John Mayall & the Bluesbreakers from 1964 to 1967, and Fl… | **clean (1)**: John McVie was born on November 26, 1945. He is a British bass guitar player. He is famous for playing in two rock bands: John Mayall & the Bluesbreakers from 1964 to 1967, and Fl…<br>**mild_loss (0.67)**: John McVie was born on November 26, 1945. He is a bass guitar player. He is famous for playing in two rock bands: John Mayall & the Bluesbreakers from 1964 to 1967, and Fleetwood …<br>**major_loss (0.33)**: John McVie was born on November 26, 1945. He is a British bass guitar player. |
| openai | Tetrigidae is an ancient family in the order Orthoptera , which also includes similar families such as crickets, grasshoppers, and their allies. | Tetrigidae is an old family of insects in the order Orthoptera. This order also includes crickets, grasshoppers, and similar insects. | **clean (1)**: Tetrigidae is an old family of insects in the order Orthoptera. This order also includes crickets, grasshoppers, and similar insects.<br>**neutral_trim (1)**: Tetrigidae is an old family of insects in the order Orthoptera. This order includes crickets, grasshoppers, and similar insects.<br>**mild_loss (0.67)**: Tetrigidae is an old family of insects in the order Orthoptera. This order also includes crickets, grasshoppers, and insects.<br>**major_loss (0.33)**: Tetrigidae is an old family of insects in the order Orthoptera. |

### FLUENCY

| Source | Original | Positive | Accepted levels |
|---|---|---|---|
| human | Tullio De Mauro (31 March 1932 – 5 January 2017) was an Italian linguist, a professor emeritus of general linguistics at the Faculty of Humanities of the University of Rome "La Sa… | Tullio De Mauro (31 March 1932 – 5 January 2017) was an Italian linguist and politician. He was also a professor of general linguistics at the Faculty of Humanities of the Univers… | **clean (1)**: Tullio De Mauro (31 March 1932 – 5 January 2017) was an Italian linguist and politician. He was also a professor of general linguistics at the Faculty of Humanities of the Univers…<br>**also_trim (1)**: Tullio De Mauro (31 March 1932 – 5 January 2017) was an Italian linguist and politician. He was a professor of general linguistics at the Faculty of Humanities of the University o…<br>**minor (0.67)**: Tullio De Mauro (31 March 1932 – 5 January 2017) was an Italian linguist and politician. He was also a professor of general linguistics at the Faculty of Humanities for the Univer…<br>**major (0.33)**: Tullio De Mauro (31 March 1932 – 5 January 2017) were an Italian linguist and politician. He was also a professor of general linguistics at the Faculty of Humanities of the Univer…<br>**major (0.33)**: Tullio De Mauro (31 March 1932 – 5 January 2017) was an Italian linguist and politician. He was also a professor of general linguistics at the Faculty of Humanities of the Univers…<br>**severe (0)**: Tullio De Mauro (31 March 1932 – 5 January 2017) were an Italian linguist and politician. He was also a professor for general linguistics at the Faculty of Humanities of the Unive… |
| gemini | John Graham McVie (born 26 November 1945) is a British bass guitarist, best known as a member of the rock bands John Mayall & the Bluesbreakers from 1964 to 1967 and Fleetwood Mac… | John McVie was born on November 26, 1945. He is a British bass guitar player. He is famous for playing in two rock bands: John Mayall & the Bluesbreakers from 1964 to 1967, and Fl… | **clean (1)**: John McVie was born on November 26, 1945. He is a British bass guitar player. He is famous for playing in two rock bands: John Mayall & the Bluesbreakers from 1964 to 1967, and Fl…<br>**minor (0.67)**: John McVie was born on November 26, 1945. He is a British bass guitar player. He is famous for playing on two rock bands: John Mayall & the Bluesbreakers from 1964 to 1967, and Fl…<br>**major (0.33)**: John McVie born was on November 26, 1945. He is a British bass guitar player. He is famous for playing in two rock bands: John Mayall & the Bluesbreakers from 1964 to 1967, and Fl…<br>**major (0.33)**: John McVie was born on November 26, 1945. He is a British bass guitar player. He is famous for playing on two rock bands: John Mayall & the Bluesbreakers from 1964 at 1967, and Fl…<br>**severe (0)**: John McVie born was on November 26, 1945. He are a British bass guitar player. He are famous for playing in two rock bands: John Mayall & the Bluesbreakers from 1964 to 1967, and … |
| openai | Tetrigidae is an ancient family in the order Orthoptera , which also includes similar families such as crickets, grasshoppers, and their allies. | Tetrigidae is an old family of insects in the order Orthoptera. This order also includes crickets, grasshoppers, and similar insects. | **clean (1)**: Tetrigidae is an old family of insects in the order Orthoptera. This order also includes crickets, grasshoppers, and similar insects.<br>**also_trim (1)**: Tetrigidae is an old family of insects in the order Orthoptera. This order includes crickets, grasshoppers, and similar insects.<br>**minor (0.67)**: Tetrigidae is an old family of insects in order Orthoptera. This order also includes crickets, grasshoppers, and similar insects.<br>**major (0.33)**: Tetrigidae is a family old of insects in the order Orthoptera. This order also includes crickets, grasshoppers, and similar insects.<br>**major (0.33)**: Tetrigidae is an old family for insects in order Orthoptera. This order also includes crickets, grasshoppers, and similar insects.<br>**severe (0)**: Tetrigidae are a family old of insects in order Orthoptera. This order also includes crickets, grasshoppers, and similar insects. |

### OMIT

| Source | Original | Positive | Accepted levels |
|---|---|---|---|
| human | Southcentral Alaska is the portion of the U.S. state of Alaska consisting of the shorelines and uplands of the central Gulf of Alaska. | Southcentral Alaska is a part of the U.S. state of Alaska. It is around the Gulf of Alaska. | **clean (1)**: Southcentral Alaska is a part of the U.S. state of Alaska. It is around the Gulf of Alaska.<br>**major (0)**: Southcentral Alaska is a part of the U. S. state of Alaska. It is around the shorelines and uplands of the central Gulf of Alaska. |
| gemini | A wasp is any insect of the order Hymenoptera and suborder Apocrita that is neither a bee nor an ant. | A wasp is an insect that is not a bee and not an ant. | **clean (1)**: A wasp is an insect that is not a bee and not an ant.<br>**major (0)**: A wasp is an insect of the order Hymenoptera and suborder Apocrita that is not a bee and not an ant. |
| gemini | Zakia Soman is a women's rights activist from India and one of the founding members of Bharatiya Muslim Mahila Andolan, a membership based human rights movement. | Zakia Soman is a women's rights activist from India. She helped start a human rights group for Muslim women called Bharatiya Muslim Mahila Andolan. | **clean (1)**: Zakia Soman is a women's rights activist from India. She helped start a human rights group for Muslim women called Bharatiya Muslim Mahila Andolan.<br>**major (0)**: Zakia Soman is a women's rights activist from India. She helped start a human rights group for Muslim women called Bharatiya Muslim Mahila Andolan, a membership based human rights… |

### SYN

| Source | Original | Positive | Accepted levels |
|---|---|---|---|
| human | The shell of the abalone is exceptionally strong and is made of microscopic calcium carbonate tiles stacked like bricks. | The shell of the abalone is known for being very strong. It is made of very tiny calcium carbonate tiles stacked like bricks. | **clean (1)**: The shell of the abalone is known for being very strong. It is made of very tiny calcium carbonate tiles stacked like bricks.<br>**major (0)**: The shell of the abalone is known for being very strong. It is made of microscopic calcium carbonate tiles stacked like bricks. |
| gemini | Volans is a constellation in the southern sky. | Volans is a group of stars in the southern sky. | **clean (1)**: Volans is a group of stars in the southern sky.<br>**major (0)**: Volans is a constellation in the southern sky. |
| openai | Fire Salamanders can have a very long lifespan. | Fire salamanders can live for a very long time. | **clean (1)**: Fire salamanders can live for a very long time.<br>**major (0)**: Fire salamanders can live for a very long lifespan. |

### EXPL

| Source | Original | Positive | Accepted levels |
|---|---|---|---|
| human | Zakia Soman is a women's rights activist from India and one of the founding members of Bharatiya Muslim Mahila Andolan, a membership based human rights movement. | Zakia Soman (Arabic: زكية سومان ) is an activist from India. She is the head of the human rights group Bharatiya Muslim Mahila Andolan (BMMA). | **clean (1)**: Zakia Soman (Arabic: زكية سومان ) is an activist from India. She is the head of the human rights group Bharatiya Muslim Mahila Andolan (BMMA).<br>**major (0)**: Zakia Soman is an activist from India. She is the head of the human rights group Bharatiya Muslim Mahila Andolan (BMMA). |
| human | Monte Fitz Roy (also known as Cerro Chaltén, Cerro Fitz Roy, or simply Mount Fitz Roy) is a mountain in Patagonia, on the border between Argentina and Chile. | Monte Fitz Roy (also known as Cerro Chaltén, Cerro Fitz Roy, or simply Mount Fitz Roy) is a mountain in the border between Argentina and Chile that is located near the village of… | **clean (1)**: Monte Fitz Roy (also known as Cerro Chaltén, Cerro Fitz Roy, or simply Mount Fitz Roy) is a mountain in the border between Argentina and Chile that is located near the village of…<br>**major (0)**: Monte Fitz Roy (also known as Cerro Chalte ́ n, Cerro Fitz Roy, or simply Mount Fitz Roy) is a mountain in the border between Argentina and Chile. |
| human | Conjunction is a term used in positional astronomy and astrology. | Conjunction is a term in astronomy and astrology meaning two planets lining up in the sky. | **clean (1)**: Conjunction is a term in astronomy and astrology meaning two planets lining up in the sky.<br>**major (0)**: Conjunction is a term in astronomy and astrology. |

### MOD

| Source | Original | Positive | Accepted levels |
|---|---|---|---|
| human | Tullio De Mauro (31 March 1932 – 5 January 2017) was an Italian linguist, a professor emeritus of general linguistics at the Faculty of Humanities of the University of Rome "La Sa… | Tullio De Mauro (31 March 1932 – 5 January 2017) was an Italian linguist and politician. He was also a professor of general linguistics at the Faculty of Humanities of the Univers… | **clean (1)**: Tullio De Mauro (31 March 1932 – 5 January 2017) was an Italian linguist and politician. He was also a professor of general linguistics at the Faculty of Humanities of the Univers…<br>**mild (0.5)**: Tullio De Mauro (31 March 1932 – 5 January 2017) was an Italian linguist and politician. At the Faculty of Humanities of the University of Rome, he was also a professor of general…<br>**major (0)**: At the Faculty of Humanities of the University of Rome, he was also a professor of general linguistics. Tullio De Mauro (31 March 1932 – 5 January 2017) was an Italian linguist an… |
| gemini | John Graham McVie (born 26 November 1945) is a British bass guitarist, best known as a member of the rock bands John Mayall & the Bluesbreakers from 1964 to 1967 and Fleetwood Mac… | John McVie was born on November 26, 1945. He is a British bass guitar player. He is famous for playing in two rock bands: John Mayall & the Bluesbreakers from 1964 to 1967, and Fl… | **clean (1)**: John McVie was born on November 26, 1945. He is a British bass guitar player. He is famous for playing in two rock bands: John Mayall & the Bluesbreakers from 1964 to 1967, and Fl…<br>**mild (0.5)**: John McVie was born on November 26, 1945. He is a British bass guitar player. From 1964 to 1967, he is famous for playing in two rock bands: John Mayall & the Bluesbreakers, and F…<br>**major (0)**: John McVie was born on November 26, 1945. From 1964 to 1967, he is famous for playing in two rock bands: John Mayall & the Bluesbreakers, and Fleetwood Mac since 1967. He is a Bri… |
| openai | Tetrigidae is an ancient family in the order Orthoptera , which also includes similar families such as crickets, grasshoppers, and their allies. | Tetrigidae is an old family of insects in the order Orthoptera. This order also includes crickets, grasshoppers, and similar insects. | **clean (1)**: Tetrigidae is an old family of insects in the order Orthoptera. This order also includes crickets, grasshoppers, and similar insects.<br>**mild (0.5)**: In the order Orthoptera, Tetrigidae is an old family of insects. This order also includes crickets, grasshoppers, and similar insects.<br>**major (0)**: This order also includes crickets, grasshoppers, and similar insects. In the order Orthoptera, Tetrigidae is an old family of insects. |

### ILLOC

| Source | Original | Positive | Accepted levels |
|---|---|---|---|
| gemini | The Golden Rule is the principle of treating others as you want to be treated. | The Golden Rule means you should treat other people the way you want them to treat you. | **clean (1)**: The Golden Rule means you should treat other people the way you want them to treat you.<br>**direct_control (1)**: The Golden Rule implies that you should behave towards others as you would like them to behave towards you.<br>**indirect (0)**: The Golden Rule means that people should treat other people the way they want to be treated. |
| openai | The Golden Rule is the principle of treating others as you want to be treated. | The Golden Rule means treating other people the way you want to be treated. | **clean (1)**: The Golden Rule means treating other people the way you want to be treated.<br>**indirect (0)**: The Golden Rule means that other people are treated the way one wants to be treated. |
| gemini | This belief most likely stemmed from the fact that it is possible to have the Furby say certain pre-programmed words or phrases more often by petting it whenever it said these wor… | People probably believed this because you could make a Furby say certain words more often. You did this by petting it when it spoke. | **clean (1)**: People probably believed this because you could make a Furby say certain words more often. You did this by petting it when it spoke.<br>**indirect (0)**: People believed this because Furby could say certain words more often. You did this by petting it when it spoke. |

## Full-10K projection

The smoke produced **4,554 rows** from 200 originals; linear projection is **227,700 rows** for 10,000 originals. The positive NLI pass covered the actual 10K input and used 0.08 GPU-hours. The degradation smoke used 0.15 GPU-hours; a linear 10K projection is 7.7 GPU-hours, or 7.8 including the positive filter.

This is a capacity projection, not a yield promise: eligibility varies with the positive source and full-corpus batching will change throughput.

## Adapter findings

- Heavily rewritten machine positives reduce aligned OMIT/SYN/EXPL eligibility. Gemini and OpenAI rewrites often split the evidence across more edit blocks than human positives.
- MOD requires both a long sentence and a dependent adjacent sentence pair, so short or aggressively split positives are ineligible.
- ILLOC remains intentionally scarce because only direct questions, directives, or reader address are valid hosts.
- The adapters only map `original`/`simple`, IDs, source, and checker metadata into existing Phase 6 contracts. Generation rules, prompts, models, and thresholds were not rewritten.

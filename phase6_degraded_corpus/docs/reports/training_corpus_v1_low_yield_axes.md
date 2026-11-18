# Training corpus v1: tolerant alignment for low-yield axes

## Method

Legacy mode is unchanged and remains the default. The opt-in tolerant mode first aligns each original sentence to its best one-to-three-sentence positive window, then finds token edits locally. OMIT restores an unmatched balanced original content span; SYN restores a rarer original content word aligned by lemma/POS and relative position to a simpler word; EXPL removes only inserted spans with an explicit definition/gloss cue. Quoted edits remain excluded. One valid undo is a `major` example when it is the only usable site; when two independent sites and their combination all pass, one undo is `mild` and two undos are `major`, matching the existing graded-group definition.

Every emitted degraded row passed the existing Phase 6 CoLA threshold `min(tau_accept, clean - delta)` and the axis-specific NLI checks. No generated degradations or paid APIs were used.

## Legacy rejection reasons

Every legacy-ineligible LLM pair receives one ordered reason. Earlier structural gates take precedence, so counts are exhaustive rather than overlapping.

| Axis | Source | Reason | Pairs |
|---|---|---|---:|
| EXPL | gemini | `edit_touches_quote` | 18 |
| EXPL | gemini | `length_ratio_outside_0.5_1.6` | 4 |
| EXPL | gemini | `no_axis_specific_site` | 71 |
| EXPL | gemini | `no_insert_block` | 47 |
| EXPL | gemini | `overlap_below_0.4` | 52 |
| EXPL | gemini | `too_many_edit_blocks` | 8 |
| EXPL | openai | `edit_touches_quote` | 25 |
| EXPL | openai | `length_ratio_outside_0.5_1.6` | 4 |
| EXPL | openai | `no_axis_specific_site` | 89 |
| EXPL | openai | `no_insert_block` | 60 |
| EXPL | openai | `overlap_below_0.4` | 12 |
| EXPL | openai | `too_many_edit_blocks` | 10 |
| OMIT | gemini | `edit_touches_quote` | 6 |
| OMIT | gemini | `length_ratio_outside_0.5_1.6` | 4 |
| OMIT | gemini | `no_axis_specific_site` | 13 |
| OMIT | gemini | `no_delete_block` | 32 |
| OMIT | gemini | `omit_has_positive_insertion` | 18 |
| OMIT | gemini | `overlap_below_0.4` | 52 |
| OMIT | gemini | `too_many_edit_blocks` | 67 |
| OMIT | openai | `edit_touches_quote` | 8 |
| OMIT | openai | `length_ratio_outside_0.5_1.6` | 4 |
| OMIT | openai | `no_axis_specific_site` | 9 |
| OMIT | openai | `no_delete_block` | 54 |
| OMIT | openai | `omit_has_positive_insertion` | 18 |
| OMIT | openai | `overlap_below_0.4` | 12 |
| OMIT | openai | `too_many_edit_blocks` | 90 |
| SYN | gemini | `edit_touches_quote` | 6 |
| SYN | gemini | `length_ratio_outside_0.5_1.6` | 4 |
| SYN | gemini | `no_axis_specific_site` | 56 |
| SYN | gemini | `no_replace_block` | 8 |
| SYN | gemini | `overlap_below_0.4` | 52 |
| SYN | gemini | `too_many_edit_blocks` | 67 |
| SYN | openai | `edit_touches_quote` | 8 |
| SYN | openai | `length_ratio_outside_0.5_1.6` | 4 |
| SYN | openai | `no_axis_specific_site` | 71 |
| SYN | openai | `no_replace_block` | 6 |
| SYN | openai | `overlap_below_0.4` | 12 |
| SYN | openai | `too_many_edit_blocks` | 90 |

## Matched 200-original comparison

Both modes use the same seeded 200 train originals and all three sources (600 positive pairs). The pass rate is valid generated candidates divided by scored candidates; groups count pairs with at least one materialized degraded level.

| Mode | Axis | Source | Eligible pairs | Groups | Candidate check pass | Rows by level |
|---|---|---|---:|---:|---:|---|
| legacy | OMIT | human | 12 | 9 | 62.5% (10/16) | clean=9, major=9 |
| legacy | OMIT | gemini | 8 | 5 | 41.7% (5/12) | clean=5, major=5 |
| legacy | OMIT | openai | 5 | 0 | 0.0% (0/5) | — |
| legacy | SYN | human | 6 | 6 | 100.0% (6/6) | clean=6, major=6 |
| legacy | SYN | gemini | 7 | 7 | 72.7% (8/11) | clean=7, major=7 |
| legacy | SYN | openai | 9 | 6 | 53.8% (7/13) | clean=6, major=6 |
| legacy | EXPL | human | 3 | 3 | 100.0% (3/3) | clean=3, major=3 |
| legacy | EXPL | gemini | 0 | 0 | — | — |
| legacy | EXPL | openai | 0 | 0 | — | — |
| tolerant | OMIT | human | 63 | 32 | 48.4% (46/95) | clean=32, major=32, mild=5 |
| tolerant | OMIT | gemini | 61 | 27 | 39.8% (33/83) | clean=27, major=27, mild=2 |
| tolerant | OMIT | openai | 32 | 16 | 42.9% (18/42) | clean=16, major=16 |
| tolerant | SYN | human | 48 | 13 | 21.0% (13/62) | clean=13, major=13 |
| tolerant | SYN | gemini | 73 | 37 | 40.2% (51/127) | clean=37, major=37, mild=5 |
| tolerant | SYN | openai | 56 | 34 | 48.9% (44/90) | clean=34, major=34, mild=4 |
| tolerant | EXPL | human | 8 | 5 | 62.5% (5/8) | clean=5, major=5 |
| tolerant | EXPL | gemini | 2 | 1 | 50.0% (1/2) | clean=1, major=1 |
| tolerant | EXPL | openai | 2 | 2 | 100.0% (2/2) | clean=2, major=2 |

## Full accepted-positive run

The positives file contains **9,895 distinct originals** and **22,054 accepted positive pairs** across train and dev. This is the available post-filter version of the nominal 10K source set.

| Axis | Source | Level | Rows |
|---|---|---|---:|
| OMIT | human | clean | 531 |
| OMIT | human | mild | 33 |
| OMIT | human | major | 531 |
| OMIT | gemini | clean | 1241 |
| OMIT | gemini | mild | 95 |
| OMIT | gemini | major | 1241 |
| OMIT | openai | clean | 858 |
| OMIT | openai | mild | 38 |
| OMIT | openai | major | 858 |
| SYN | human | clean | 320 |
| SYN | human | mild | 18 |
| SYN | human | major | 320 |
| SYN | gemini | clean | 1826 |
| SYN | gemini | mild | 208 |
| SYN | gemini | major | 1826 |
| SYN | openai | clean | 2596 |
| SYN | openai | mild | 556 |
| SYN | openai | major | 2596 |
| EXPL | human | clean | 73 |
| EXPL | human | mild | 1 |
| EXPL | human | major | 73 |
| EXPL | gemini | clean | 70 |
| EXPL | gemini | mild | 1 |
| EXPL | gemini | major | 70 |
| EXPL | openai | clean | 51 |
| EXPL | openai | mild | 1 |
| EXPL | openai | major | 51 |

## Random tolerant-mode examples

Ten deterministic random degraded rows per axis were reviewed for whether they plausibly represent the same simplification with only the target strategy undone. The final column records the review finding.

### OMIT

| Original | Positive | Degraded | Level | Review flag |
|---|---|---|---|---|
| Unfortunately he quickly discovered that when trying to draw a pipeline, he lacked the tools. | Unfortunately, he soon found out that he did not have the tools to draw a pipeline. | Unfortunately, he soon found out that he did not have the tools to draw a pipeline, he lacked the tools. | major | Flag: duplicated clause; not a clean omission undo |
| Instead of deserting his companions, Boog reconciles with Elliot and helps the animals defend themselves using supplies taken from an RV owned by couple named Bob and Bobbie, who are looking for Bigfoot, while their pet dachshund Mr. Weenie joins with the forest animals. | Instead of deserting his companions, Boog decides to take Elliot with him, but the other animals want to live in the garage too, but they realize there is no way out because the hunters have already gathered around the forest. Boog decides that they should defend themselves, and they collect supplies from Bob and Bobby's (two scientists) RV while their pet dachshund Mr. Weenie (Cody Cameron) joins the animals. | Instead of deserting his companions, Boog decides to take Elliot with him, but the other animals want to live in the garage too, but they realize there is no way out because the hunters have already gathered around the forest. Boog decides that they should defend themselves, and they collect supplies from a RV owned by couple named Bob and Bobby's (two scientists) RV while their pet dachshund Mr. Weenie (Cody Cameron) joins the animals. | major | Flag: malformed duplicate RV phrase |
| If Mirotic doesn't sign an offer sheet, it's possible he could play next season on his $7.2 million qualifying offer and re-enter free agency unrestricted next summer. | Mirotic might not sign a new contract. If that happens, he could play next season for $7.2 million. Then, he can look for a new team next summer. | Mirotic might not sign a new contract. If that happens, it's possible he could play next season for $ 7. 2 million. Then, he can look for a new team next summer. | major | No issue seen |
| With an area of 238397 km2 , Romania is the largest country in Southeastern Europe and the twelfth-largest in Europe. | Romania is a large country. It is the biggest country in Southeastern Europe. | Romania is a large country. It is the biggest country in Southeastern Europe and the twelfth-largest in Europe. | mild | No issue seen |
| A NICAM exec is quoted as saying:This, as you might imagine, caused a bit of an uproar in Iceland, with people speaking out against SMAIS. | A person from NICAM said this made people in Iceland very angry with SMAIS. | A person from NICAM said this made people in Iceland very angry with people speaking out against SMAIS. | major | Flag: changes who is angry with whom |
| Pushing for gay marriage, then, while a laudable and important goal, did not come out of Cuomo's long, principled devotion to the cause (he was one of the later converts among New York officials to supporting same-sex marriage), but rather due to his own political calculations. | So, although supporting gay marriage was a good and important goal, Cuomo did not do it because he had long believed in it. He was one of the later New York officials to support same-sex marriage. He did it for his own political reasons. | So, although supporting gay marriage was a good and important goal, Cuomo did not do it because he had long believed in it. He was one of the later converts among New York officials to support same-sex marriage. He did it for his own political reasons. | major | No issue seen |
| The supreme leader, whose role is to oversee Iran’s multi polar political system, previously called for wide participation before the last presidential election in 2013, in which Rouhani trounced a fractious field of conservatives by unifying moderate voters and winning over reformists. | Before the 2013 election, Iran's supreme leader asked people to vote. Rouhani won the election by bringing moderate and reformist voters together against a divided group of conservatives. | Before the 2013 election, Iran's supreme leader asked people to vote. Rouhani won the election by bringing moderate and reformist voters together against a divided group of conservatives by unifying moderate voters and winning over reformists. | mild | No issue seen |
| Instead of vision, the animal is thought to use olfaction (smell) as the primary sense for foraging and for locating and identifying potential mates. | The animal probably uses its sense of smell instead of sight to find food and mates. | The animal probably uses its sense of smell instead of sight to find food and for locating and identifying potential mates. | major | No issue seen |
| What still requires explanation, however, is the ability of the French peasants not only to establish certain freedoms and property rights vis- à-vis the landlords in the first place, but to retain them over an extraordinarily long historical epoch - in particular, through the period in which their English counterparts ceased to be able to do so. | What still needs explanation is how the French peasants were able not only to win some freedoms and property rights from the landlords, but also to keep them for a very long time. This was especially true during the period when peasants in England could no longer do so. | What still needs explanation is how the French peasants were able not only to win some freedoms and property rights from the landlords in the first place, but also to keep them for a very long time. This was especially true during the period when peasants in England could no longer do so. | major | No issue seen |
| The basic process consists of boiling water in a kettle, freshly grinding your coffee beans, placing the grounds in a device called a dripper, and then carefully pouring the water over the coffee. | First, boil water in a kettle. Next, grind fresh coffee beans. Put the coffee in a dripper. Then, slowly pour the hot water over the coffee. | First, boil water in a kettle. Next, grind fresh coffee beans. Put the coffee in a device called a dripper. Then, slowly pour the hot water over the coffee. | major | No issue seen |

### SYN

| Original | Positive | Degraded | Level | Review flag |
|---|---|---|---|---|
| While this is implied in other places of the post, this is an explicit example of such a setup. | This is also suggested in other parts of the post, but here it is shown clearly. | This is also implied in other parts of the post, but here it is shown clearly. | major | No issue seen |
| 7) The airline staffers restrain him while he is on the ground, obviously to prevent further assaults. | The airline staff hold him down on the ground to stop him from attacking again. | The airline staffers hold him down on the ground to prevent him from attacking again. | major | No issue seen |
| The player's aim is to score as many points as possible. | Players want to score as many points as they can. | Players aim to score as many points as they can. | major | No issue seen |
| The river rises south of Vittoria, midway between Bathurst and Orange and generally flows south and west, joined by eight minor tributaries, flowing through Carcoar Lake where its flow is regulated, before reaching its mouth at the Lachlan River, east of Gooloogong; dropping 674 m over its course of 165 km . | The Belubula River starts south of Vittoria, between Bathurst and Orange. It flows south and west for 165 kilometres and drops 674 metres. Along the way, eight smaller streams join it, and it flows through Carcoar Lake, where the water flow is controlled. Finally, it flows into the Lachlan River, east of Gooloogong. | The Belubula River starts south of Vittoria, between Bathurst and Orange. It flows south and west for 165 kilometres and drops 674 metres. Along the way, eight smaller streams join it, and it flows through Carcoar Lake, where the water flow is regulated. Finally, it flows into the Lachlan River, east of Gooloogong. | major | No issue seen |
| A machinist is a person who machines using hand tools and machine tools to create or modify a part that is made of metal, plastics, or wood. | A machinist uses tools and machines to make or change parts made of metal, plastic, or wood. | A machinist uses tools and machines to make or modify parts made of metal, plastic, or wood. | major | No issue seen |
| Many women experience painful cramps, also known as dysmenorrhea, during menstruation. | Many women have painful cramps during their period. | Many women have painful cramps during menstruation. | major | No issue seen |
| The Markbygden Wind Farm will be a series of interconnected wind farms in the Markbygden area west of Piteå, Norrbotten county in northern Sweden. | The Markbygden Wind Farm will be a group of connected wind farms in the Markbygden area, west of Piteå in Norrbotten County, northern Sweden. | The Markbygden Wind Farm will be a group of interconnected wind farms in the Markbygden area, west of Piteå in Norrbotten County, northern Sweden. | major | No issue seen |
| The team relocated from Houston to the state of Tennessee in 1997, first playing in Memphis for one season before moving to Nashville. | The team moved from Houston to Tennessee in 1997. It first played in Memphis for one season, then moved to Nashville. | The team relocated from Houston to Tennessee in 1997. It first played in Memphis for one season, then moved to Nashville. | major | No issue seen |
| After completing these levels, the game returns to the title screen as if completed, and is now replayable as if in a harder mode. | After you finish these levels, the game goes back to the title screen as if you have finished it. You can then play it again in a harder mode. | After completing these levels, the game returns to the title screen as if you have finished it. You can then play it again in a harder mode. | major | No issue seen |
| Well, neither can I… The reality is that every new technology brings new things but always lacks some core features of the previous one. | I cannot do that either. Every new technology brings new things, but it always misses some important features of the old technology. | I cannot do that either. Every new technology brings new things, but it always misses some important features of the previous technology. | major | No issue seen |

### EXPL

| Original | Positive | Degraded | Level | Review flag |
|---|---|---|---|---|
| The term web page usually refers to what is visible, but may also refer to the contents of the source code itself, which is usually a text file containing hypertext written in HTML or a comparable markup language. | A web page is usually what you see on the screen. But it can also mean the hidden computer code that makes the page work. | A web page is usually what you see on the screen. | major | No issue seen |
| Falsely-solid, or, semisolid is the physical term for something whose state lies between a solid and a liquid. | Semisolid means something that is partly solid and partly liquid. | Semisolid is partly solid and partly liquid. | major | No issue seen |
| The Hainish Cycle consists of a number of science fiction novels and stories by Ursula K. Le Guin. | Ursula K. Le Guin wrote many science fiction stories and novels. This group of stories is called the Hainish Cycle. | the Hainish Cycle. | major | Flag: removal leaves a sentence fragment |
| Stephen Jay Gould's popular 1989 account of this work, Wonderful Life,[24] brought the matter into the public eye and raised questions about what the explosion represented. | In 1989, a famous book called Wonderful Life by Stephen Jay Gould made this topic famous. It also raised questions about what the explosion meant. | Stephen Jay Gould made this topic famous. It also raised questions about what the explosion meant. | major | No issue seen |
| Vaginal bleeding is any bleeding through the vagina, including bleeding from the vaginal wall itself, as well as (and more commonly) bleeding from another location of the female reproductive system, often the uterus. Generally, it is either part of a normal menstrual cycle or is caused by hormonal or other problems of the reproductive system, such as abnormal uterine bleeding. | Vaginal bleeding is bleeding from the vagina. Most of the time, the blood comes from the uterus, which is the organ where a baby grows. Vaginal bleeding can be part of a normal monthly period. It can also be caused by problems with the body's hormones or reproductive system. | Vaginal bleeding is bleeding from the vagina. Most of the time, the blood comes from the uterus. Vaginal bleeding can be part of a normal monthly period. It can also be caused by problems with the body's hormones or reproductive system. | major | No issue seen |
| Boris Vadimovich Berezovsky is a Russian pianist. | Boris Berezovsky (Russian: Бори́с Вади́мович Березо́вский; born Moscow, 4 January 1969) is a famous Russian pianist. Boris is an excellent jazz pianist and performs with his trio in Russian clubs. | Boris Berezovsky is a famous Russian pianist. Boris is an excellent jazz pianist and performs with his trio in Russian clubs. | major | No issue seen |
| The collision between the fractious political world of the Greeks and the enormous empire of the Persians began when Cyrus the Great conquered the Greek-inhabited region of Ionia in 547 BC. | The conflict between the divided Greek city-states and the large Persian Empire began when Cyrus the Great conquered Ionia, a Greek area, in 547 BC. | The conflict between the divided Greek city-states and the large Persian Empire began when Cyrus the Great conquered Ionia in 547 BC. | major | No issue seen |
| Conjunction is a term used in positional astronomy and astrology. | Conjunction is a term in astronomy and astrology meaning two planets lining up in the sky. | Conjunction is a term in astronomy and astrology. | major | No issue seen |
| The Helsinki Stock Exchange is a stock exchange located in Helsinki, Finland. | The Helsinki Stock Exchange (formerly OMX Helsinki, officially NASDAQ OMX Helsinki) is a stock exchange that is in Helsinki, Finland. | The Helsinki Stock Exchange is a stock exchange that is in Helsinki, Finland. | major | No issue seen |
| Final Fantasy VI, also known as Final Fantasy III from its marketing for its initial North American release in 1994, is a role-playing video game developed and published by Japanese company Square for the Super Nintendo Entertainment System. | Final Fantasy VI is a video game. The Japanese company Square made it for the Super Nintendo in 1994. When it first came out in North America, people called it Final Fantasy III. | Final Fantasy VI is a video game. The Japanese company Square made it for the Super Nintendo in 1994. | major | No issue seen |


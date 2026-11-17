# `training_corpus_v1` English source pool

The rebuilt source pool contains 153,822 distinct originals after evaluation
exclusion, cross-source deduplication, web cleanup, and per-source caps. The
default run sampled 20,000 OpenWebText documents with seed `20261116` and
retained 50,000 web sentences.

| Source | Human pair | Original only | Total |
|---|---:|---:|---:|
| ASSET | 194 | 1,345 | 1,539 |
| WikiAutoEN | 59,735 | 40,265 | 100,000 |
| Wikipedia-Vikidia | 0 | 2,283 | 2,283 |
| OpenWebText | 0 | 50,000 | 50,000 |
| **Total** | **59,929** | **93,893** | **153,822** |

The exclusion gate rejected 19,055 candidate occurrences by exact strong-key
match and 409 by word-Jaccard similarity of at least 0.8. A further 18,572
candidate occurrences duplicated an already retained original. Source caps
rejected 884,177 candidate occurrences, mostly web sentences encountered after
the 50,000-row cap and wider WikiAutoEN originals after its 100,000-row cap.

Web cleanup rejected sentences before those pool-level gates as follows:

| Rule | Rejected occurrences |
|---|---:|
| Basic length/URL/code/alphabetic quality | 97,144 |
| Configured boilerplate regex | 8,345 |
| No lowercase word after the first token | 334 |
| No finite-looking final punctuation | 3,242 |
| Same normalized sentence in at least three documents | 1,211 |

## Seeded examples

Examples were selected independently of pool construction with reservoir
sampling and seed `20261116`. The bracketed value is the row level.

### ASSET

1. `[human_pair]` Alcazar have taken part in Melodifestivalen, the annual competition that selects Sweden's entries for the Eurovision Song Contest, on numerous occasions.
2. `[human_pair]` Her due release date, with remissions, is currently 12 April 2024.
3. `[original_only]` Although she had previously spoken in fantasies and dream sequences, Maggie's first word spoken in the normal continuity of the series occurred in "Lisa's First Word", when she was voiced by Elizabeth Taylor.
4. `[original_only]` The Double Standard View is the official position of the Roman Catholic Church.
5. `[original_only]` It is possible that the Berber Muslim Almoravids were originally from the area.
6. `[original_only]` Out of 18,217 participants in the national casting, she was chosen among the 19 candidates to appear on the TV show.
7. `[original_only]` First Fleet is the name given to the 11 ships which sailed from Great Britain on 13 May 1787 with about 1,487 people to establish the first European colony in New South Wales.
8. `[original_only]` It is located near the cities of Lille and Tourcoing and the Belgian border.
9. `[original_only]` The Hubble Space Telescope observed Fortuna in 1993.
10. `[original_only]` He was considered by many to be a saint.

### WikiAutoEN

1. `[original_only]` It is produced by the reaction of thallium with oxygen or hydrogen peroxide in an alkaline thallium(I) solution.
2. `[human_pair]` A soundcheck is the preparation that takes place before a concert, speech, or similar performance, when the performer and the sound crew run through a small portion of the upcoming show on the venue's sound reinforcement system or PA system to make sure that the sound in the venue's front of house and stage monitor sound systems are producing clear sound that is at the right volume and which has the correct mix and tonal balance (a process done using the mixing console).
3. `[human_pair]` Jerzy Oskar Stuhr (] ; born 18 April 1947) is one of the most popular, influential and versatile Polish film and theatre actors.
4. `[human_pair]` The Apache License is a permissive free software license written by the Apache Software Foundation (ASF).
5. `[human_pair]` The ocean sunfish or common mola ("Mola mola") is one of the heaviest known bony fishes in the world.
6. `[human_pair]` During a film career that began at age 46 and lasted almost 30 years, he appeared in nearly 200 films as well as numerous plays.
7. `[human_pair]` The Anglo-Afghan Treaty of 1919, also known as the Treaty of Rawalpindi, was an armistice made between the United Kingdom and Afghanistan during the Third Anglo-Afghan War.
8. `[human_pair]` Leonardo was exposed to both theoretical training and a wide range of technical skills, including drafting, chemistry, metallurgy, metal working, plaster casting, leather working, mechanics, and wood-work, as well as the artistic skills of drawing, painting, sculpting, and modelling.
9. `[human_pair]` Another function of the cephalofoil is suggested by an observation of a great hammerhead attacking a southern stingray ("Dasyatis americana") in the Bahamas: the shark first knocked the ray to the sea bottom with a powerful blow from above, and then pinned it with its head while pivoting to take a large bite from each side of the ray's pectoral fin disc.
10. `[original_only]` Irwin was born in Des Moines, Iowa, and was married to La Verne Marie Grapski.

### Wikipedia-Vikidia

1. `[original_only]` Under Justinian's patronage the San Vitale in Ravenna, which features two famous mosaics representing Justinian and Theodora, was completed.
2. `[original_only]` Mesopotamian people invented many technologies including metal and copper-working, glass and lamp making, textile weaving, flood control, water storage, and irrigation.
3. `[original_only]` The main river is navigable for large ocean steamers to Manaus, upriver from the mouth.
4. `[original_only]` Hanoi ( or ; ) is the capital of Vietnam.
5. `[original_only]` It was the first opera specifically composed for television in America.
6. `[original_only]` The higher the probability of an event, the more likely it is that the event will occur.
7. `[original_only]` On November 8, 2016, Republican Party presidential nominee Donald Trump defeated Democratic nominee Hillary Clinton to become the President-elect of the United States.
8. `[original_only]` One ancient source says that he possessed the Cap of invisibility. His chariot, drawn by four black horses, made for a fearsome and impressive sight. These beasts were variously named as, according to are often referred to as being alternate names for Hades.
9. `[original_only]` Despite most attacks going unreported, the Nile crocodile along with the saltwater crocodile is estimated to kill hundreds (possibly thousands) of people each year, which is more than all other crocodilian species combined.
10. `[original_only]` Proxima Centauri is a small, low-mass star located away from the Sun in the southern constellation of Centaurus.

### OpenWebText

1. `[original_only]` It might seem like something of a childish subject, but there are some interesting chemical compounds present in the materials we expel from our bodies.
2. `[original_only]` He turned on Morning Joe just in time to hear Mika Brzezinski speculate that his career as attorney general may be over.
3. `[original_only]` We took turns watching over Mom.
4. `[original_only]` (Belinda has said that her account was hacked.)
5. `[original_only]` Norval ‘Sandy’ Jones, according to the North American Academy of Piping website, began piping at the age of eight under George Mars of Victoria, British Columbia, Canada.
6. `[original_only]` The talk of him taking over as attorney general, the person responsible for the protection of civil rights, has subsided in recent days.
7. `[original_only]` Provide free software for managing sales tax compliance, and hold retailers harmless for any errors that result from relying on state-provided systems and data.
8. `[original_only]` Much as I hate to break bad news, the Republican Civil War is already well underway.
9. `[original_only]` Yes, it's ridiculous, but it's also terrifying.
10. `[original_only]` The story concerns a middle-aged, moderately successful TV actress who is making an appearance on David Letterman’s talk show.
11. `[original_only]` "As for the Fowler family, they didn't seem too happy about Friday's outcome.
12. `[original_only]` No information about the circumstances of the shooting was immediately available.
13. `[original_only]` “Obviously we wanted more (business), but the competition is giving it away for free,” Bean told the Times.
14. `[original_only]` They were done by people who were trained to do them, but couldn't read them.
15. `[original_only]` Indeed, these economic historians have been able to specify clearly some of the technical and economic roots of long-term falling yields through their researches into the problems of maintaining soil fertility in the face of a shortage of animals and fertilizer, especially under conditions of backward agricultural organization and technique and low levels of investment.
16. `[original_only]` Read our full review on the 2017 Toyota Sequoia.
17. `[original_only]` “Progress” and the advancement of U.S. interests are equally undesirable because they impede al-Qaida’s sacred goal of resurrecting the 1,000-year caliphate.
18. `[original_only]` Additionally, the output is very qualitative, with humans giving an opinion about what’s happening.
19. `[original_only]` The company has been the target of a heavy and sustained denial-of-service (DoS) attack that began on Christmas Day.
20. `[original_only]` Do they crackle when you cut the cap, does the wrapper flake when you handle them?

## Milestone sample

The seeded milestone contains 30,000 originals: 15,000 from the Wikipedia half
and 15,000 from OpenWebText. It includes every available ASSET and
Wikipedia-Vikidia row. The Wikipedia half has 10,500 human pairs (70%) and
4,500 original-only rows. Each half contributes 5,000 rows from each of its
length-rank terciles. The split is a stable hash of `canonical_original_id`;
tests remain external and are not represented here.

| Source | Level | Train | Dev | Total |
|---|---|---:|---:|---:|
| ASSET | Human pair | 174 | 20 | 194 |
| ASSET | Original only | 1,216 | 129 | 1,345 |
| WikiAutoEN | Human pair | 9,324 | 982 | 10,306 |
| WikiAutoEN | Original only | 781 | 91 | 872 |
| Wikipedia-Vikidia | Original only | 2,053 | 230 | 2,283 |
| OpenWebText | Original only | 13,482 | 1,518 | 15,000 |
| **Total** |  | **27,030** | **2,970** | **30,000** |

| Half | Minimum tokens | Mean tokens | Median tokens | Maximum tokens |
|---|---:|---:|---:|---:|
| Wikipedia | 1 | 22.995 | 21 | 132 |
| Web | 6 | 21.724 | 20 | 60 |

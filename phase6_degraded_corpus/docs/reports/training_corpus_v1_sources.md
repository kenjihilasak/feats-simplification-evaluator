# `training_corpus_v1` English source pool

The source pool contains 153,822 distinct originals after evaluation exclusion,
cross-source deduplication, and per-source caps. The default run sampled 20,000
OpenWebText documents with seed `20261116` and retained 50,000 web sentences.

| Source | Human pair | Original only | Total |
|---|---:|---:|---:|
| ASSET | 194 | 1,345 | 1,539 |
| WikiAutoEN | 59,735 | 40,265 | 100,000 |
| Wikipedia-Vikidia | 0 | 2,283 | 2,283 |
| OpenWebText | 0 | 50,000 | 50,000 |
| **Total** | **59,929** | **93,893** | **153,822** |

The exclusion gate rejected 19,055 candidate occurrences by exact strong-key
match and 409 by word-Jaccard similarity of at least 0.8. A further 18,630
candidate occurrences duplicated an already retained original. Source caps
rejected 897,251 candidate occurrences, mostly web sentences encountered after
the 50,000-row cap and wider WikiAutoEN originals after its 100,000-row cap.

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

1. `[original_only]` Close view of impact crater that may have formed in ice-rich ground, as seen by HiRISE under HiWish program.
2. `[original_only]` Reports of actual tear gas fired to disperse block, which then re-formed and was kettled, hundreds reported trapped.
3. `[original_only]` Your Xbox will do the leg work of running the games, then send the video and audio to your computer where you can play them.
4. `[original_only]` This did not bode well for the night.
5. `[original_only]` "I think doing it this way puts a bad spin on the law," said Ms. Pennepacker, who has a Title IX high school consulting business and was hired by the Pittsburgh district in 2008 to conduct a voluntary audit of its high schools.
6. `[original_only]` Last year, the courts handed down at least eight decisions citing prosecutors’ improper closing arguments as grounds for reversal.
7. `[original_only]` [193] The UK has reverted to a STOVL aircraft carrier equipped with F-35B fighters.
8. `[original_only]` All three episodes, set in near and distant futures, are about how we integrate new technologies into the most intimate parts of our lives, often with hideous results.
9. `[original_only]` It's not simply a matter of changing schools, since ever-vigilant principal Mr. Belding remained on board.
10. `[original_only]` [146] Geography and climate Topographic map of Romania With an area of 238,397 square kilometres (92,046 sq mi), Romania is the largest country in Southeastern Europe and the twelfth-largest in Europe.

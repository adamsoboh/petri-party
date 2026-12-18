# Petri Party

A cartoon, Petri-dish-themed study game for the MCAT, DAT, OAT and PA-CAT. Pick one exam at a time; each has its own Daily Culture and Endless mode. Every correct answer hatches a microbe in your dish, and rarer answers grow rarer critters.

- **Daily Culture**: 7 open prompts a day, 1 minute each; rarer correct answers score more.
- **Endless**: nonstop questions for your chosen exam with subject focus, timer options and hints.
- **Flashcards**: untimed flip-and-mark review (keyboard: Space, 1, 2).
- **Review Misses** and **Progress**: missed questions return; accuracy by subject with one-tap drills.
- **Party Mode**: pass-and-play multiplayer; three timeouts and your microbe is sterilized.
- **Lab Manual**: every question and accepted answer, searchable.
- Light and dark mode toggle.

Live at **petriparty.xyz**: the root is a landing page where you pick your exam, and each exam has its own page at `/mcat`, `/dat`, `/oat` and `/pa-cat` (routed by `vercel.json`).

Static site, no build step: `index.html` (app), `bank.js` and `broad.js` (hand-written prompts) and `data/bank.js` (generated prompts).

## Question bank

Prompts live in `tools/textbook/prompts.py`: each one is tagged to the exams whose official content outline covers it (no plant content anywhere). `tools/textbook/build.py` checks every candidate answer against free OpenStax textbooks (biology, anatomy & physiology, microbiology, chemistry, organic chemistry, physics, psychology, sociology, statistics) and keeps only answers that appear in them. Answers are ranked by how often the textbooks mention them: the most-mentioned 5% are Common, the next 15% Uncommon, the next 40% Rare, the rest Exotic, and the 3 rarest Extremophile. Prompts need at least 30 accepted answers.

Topic prompts ("Name a key term from …") come from `tools/textbook/topics.py`. Each OpenStax section or chapter on an exam's outline becomes a prompt; its answers are the terms the book prints in bold there, plus key terms from the same chapter that the section uses at least twice. Sections need 12+ answers, chapters 30+ (15+ when none of their sections qualify). Plant, clinical and off-syllabus material is skipped; exam tags per chapter are in `TAGS`. Books: Biology 2e, Anatomy & Physiology 2e, Microbiology, Chemistry 2e, Organic Chemistry, College Physics 2e, University Physics 1–3, Psychology 2e, Introduction to Behavioral Neuroscience, Lifespan Development, Introduction to Sociology 3e, Introductory Statistics 2e.

To rebuild: clone the `openstax/osbooks-*` repositories, run `tools/textbook/extract.py` in that folder to make the plain-text books, then `python tools/textbook/build.py PATH/TO/txt` (broad prompts → `data/prompts.js`), `python tools/textbook/topics.py PATH/TO/clones` and `python tools/textbook/merge.py` (adds the topic prompts).

The Daily Culture serves 4 broad prompts and 3 topic prompts a day, each from a different family, and doesn't repeat a prompt until every prompt for that exam has been used.

Independent study tool, not affiliated with the AAMC, ADA, ASCO or Exam Master.

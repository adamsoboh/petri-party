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

## Generated question bank

`tools/build.py` builds 1,000+ "name a ___" prompts per exam from public data, mainly Wikidata (taxonomy, chemical compounds with RDKit functional groups, elements, enzyme classes, human proteins by biological process, anatomy, units, psychology). Every prompt has at least 30 accepted answers; rarity is ranked by how many Wikipedia languages cover each answer (top 5% Common, next 15% Uncommon, next 40% Rare, the rest Exotic, the 3 rarest Extremophile).

It runs in GitHub Actions (`.github/workflows/build-bank.yml`) when `tools/` changes on the `bank-build` branch, or by hand from the Actions tab, and pushes the result to the `bank-data` branch for review before it's copied into `data/` on `main`.

The Daily Culture rotates 7 prompts a day from 7 different topic families and doesn't repeat a prompt until every prompt for that exam has been used.

Independent study tool, not affiliated with the AAMC, ADA, ASCO or Exam Master.

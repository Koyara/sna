# Speaker Script — Mapping the Power Dynamics of the Music Industry
**Target: 8–10 minutes.** Spoken pace ≈ 140 words/min. Timing cues are per slide; total ≈ 9 min.
Speak in your own voice — this is a guide, not a word-for-word read.

---

## ⚡ Quick Cue Cards (glance version — tear this off)

One line per slide. Just the trigger + the number you must hit.

1. **Title** *(40s)* — Two questions: **STRUCTURE** (who holds the network) vs **PREDICTION** (what makes a hit). *5,800 songs · 8,000 people · 30,000 links.*
2. **Data** *(70s)* — Two sources: **Last.fm** plays (= playcount, the success metric) + **Genius** credits → **7 roles**. *30/artist stratified · 5,832 songs.* End by naming the three threads: shape · bridges · prediction.
3. **Method** *(75s)* — Last.fm plays + Genius credits → **bipartite graph** (NetworkX). Degree = hubs, **betweenness = brokers**. Correlation (1 role) vs **regression (all roles at once)**.
4. **Structure** *(70s)* — **100% one connected component**, sparse but linked → **scale-free**. *275 vs 1 · 58% one song.* Dot size = brokerage.
5. **Brokerage** *(75s)* — Top 3 brokers = **STUDIOS, not stars**. *Sterling Sound #1, 275 songs, 2× the next.* Stars sit below the infrastructure.
6. **Effect of credit** *(75s)* — Notable name → **+157% / +192% / +211%** median plays. Mann–Whitney, p<0.001. **But: association, not proof.**
7. **Regression — CENTERPIECE** *(90s)* — All roles compete → ranking **flips to Artist**, engineer **collapses to 0**. Headline: **R² = 3.8% → ~96% sits outside the credits.**
8. **Future research** *(60s)* — One-line close first: *"studio explains the network, barely the hit."* Then 4 next steps: more data · compare genres · power over time · more parameters (chase the 96%). → Thanks.

---

## Slide 1 — Title  *(~40 sec)*

Good afternoon. My project is a social network analysis of the music industry.

Instead of looking at songs or artists one at a time, I treat the whole industry as a **network of collaboration** — every person credited on a track is a point, and every shared credit is a connection. The dataset is about 5,800 songs, 8,000 contributors, and 30,000 connections between them.

I'm asking two questions, and the key is that they're different. One is **structural** — who sits at the center, who holds the network together. The other is **predictive** — does the credit list actually explain why one song does better than another. As you'll see, those two questions have very different answers.

---

## Slide 2 — Where the data comes from  *(~70 sec)*

Before any analysis, here's the raw material — and where it comes from. Two sources.

**Last.fm** gives me the success metric. For 189 artists I pull their top tracks ranked by **playcount** — the total number of times a track has been played. That's my outcome, and it runs from a few dozen plays up to 176 million. I deliberately take a *spread* per artist — big hits, mid-tier songs, and deep cuts — so the data has real variation, not only winners.

**Genius** gives me the credits. I look up each song and read its full credit list, then map everyone onto **seven standard roles** *(gesture to the right panel)*: the **producer** shapes the beat and overall sound; the **songwriter** writes the words and melody; the **composer** arranges the music; the **artist** and featured performers do the singing; and three engineers — **recording** captures the take, **mixing** balances the parts, **mastering** does the final polish. Every song becomes one row — its playcount plus everyone who touched it. About 5,800 songs.

With that, I look at three things: how the network is **shaped**, who **bridges** it, and whether the credit actually **predicts** success.

---

## Slide 3 — From credits to a network  *(~75 sec)*

Now what I *do* with that data — two technical points, briefly.

I turn the credits into a *bipartite graph* — two kinds of node, people and songs, with an edge wherever someone is credited on a track. Each song node carries its playcount, so success is built right into the structure. I built and analyzed it in Python with a library called NetworkX, and I "project" it down to person-to-person ties — two people linked if they shared a song.

Then I measure it. **Degree** is how many songs you touch — that finds the hubs. **Betweenness** is brokerage — how often you sit on the path between two other people. And on top, the statistical layer, which is the heart of it: a simple **correlation** tests one role alone, while a **regression** puts every role in at once and asks which still matters when they all compete. That's what separates a real effect from "hits just attract good people everywhere." One more — a **Mann–Whitney test** compares songs with and without a notable name, defined from separate data so it can't be circular.

---

## Slide 4 — One connected, scale-free network  *(~70 sec)*

Here's the whole network, and it answers the structure question.

First, it's **one connected piece** — a hundred percent of nodes. Across genres and decades, there are no islands; everyone is reachable from everyone else through shared collaborators.

Second, the shape. It's extremely **sparse** but still fully linked — which can only happen if a few heavily connected nodes hold it together. The numbers say it plainly: the top contributor is on 275 songs, the median person is on **one**, and 58% of everyone appears on a single track. That's a **scale-free** pattern — a few giant hubs and a very long tail.

How to read the picture: each dot is a contributor, the **size** is brokerage, the **color** is their main role, and a line means they shared a song. That dense middle is the small core that keeps the industry connected.

---

## Slide 5 — The biggest brokers are studios, not stars  *(~75 sec)*

This is the brokerage result, and it's the most surprising one.

Betweenness measures who you have to "go through" to get across the network. When I rank everyone this way, the top three are **not** artists, and not even famous producers — they're mixing and mastering **studios**.

Sterling Sound is number one — it's on 275 songs, with a brokerage score about double the next node. The reason is intuitive: nearly every record, whatever the genre, passes through a handful of finishing studios at the end. So those studios become the connective tissue between scenes that otherwise share no people.

The famous names do appear — Kanye, Max Martin, Drake, Beyoncé are here and they're genuine hubs — but they sit *below* the infrastructure the whole industry routes through. So structural power lies largely with people and places the audience never hears about. Hold that thought — because the next two slides ask whether that structural power actually makes a song succeed.

---

## Slide 6 — A notable name tracks with more plays  *(~75 sec)*

Now the effect of credit, with the simplest fair test.

To avoid circular logic, I defined "notable" people from a *separate* dataset — built before looking at any of these songs' playcounts. Then I split songs into those with and without a notable name in each role, and compared them with a **Mann–Whitney U test**, which works on rankings and doesn't assume a tidy bell curve.

The gaps are big and statistically solid. A notable producer goes with about **157%** higher median plays; a notable songwriter, **192%**; a notable mixing engineer, **211%**. Read the chart simply — gray is "without," color is "with," and color is always two-to-three times taller.

But I want to be honest about what this is: it's an **association**. It can't yet separate "the notable person helped" from "big songs simply attract notable people," and it tests each role alone, ignoring that a hit usually has notable names in several seats at once. The next slide fixes both — and the picture changes.

---

## Slide 7 — Control for everything, and the credit list barely matters  *(~90 sec)*

This is the centerpiece. A **regression** puts all the roles into one model at the same time. Each bar is a role's effect on plays *after* removing what every other role already explains.

Two things happen. First, the ranking **flips**. The artist's own track record becomes the strongest predictor, then the songwriter, then a small producer effect — and the mixing engineer, which looked like the winner a moment ago, **collapses to zero**. That earlier "win" was a small-sample artifact: only a few songs had engineer data, and they happened to be big records. Once all roles compete on the full dataset, the effect vanishes. The diagnostics are clean, so I trust this ranking.

But the bigger number is on the right. The R-squared is **3.8%**. The entire credit list — producer, songwriter, performer, all the engineers — explains under **four percent** of why one song outperforms another. The other ~96% lives somewhere else entirely: marketing, an artist's existing fanbase, playlist placement, virality, timing, luck.

That's the honest headline of the whole project — and I think it's more interesting than a clean winner would have been.

---

## Slide 8 — Where this goes next  *(~60 sec)*

Quick one-line summary before I close: **the studio explains the network, but it barely explains the hit** — the credit list accounts for only ~4% of why a song succeeds. So the obvious next step is to go chase the other 96%. Four directions:

- **Collect more data** — a wider artist pool, more songs and deeper credits, especially more engineer coverage, which was thin here.
- **Compare genres** — build one network *per genre* and see whether hip-hop, pop and country have different brokers and power structures.
- **Track power over time** — rebuild the ranking decade by decade: is the structural elite stable, or does it turn over?
- **Add more parameters** — features beyond the credits (label, release timing, playlist reach, audio features) — that's where most of the missing 96% probably lives.

Each of those sharpens either the structural picture or the predictive one. Thank you — I'm happy to take questions.

---

### Likely questions — quick answers
- **Why is R² so low?** Streaming success is driven mostly by things outside the studio — marketing, fanbase, timing. A low R² is the finding, not a failure.
- **Isn't betweenness for studios just because they're on many songs?** Partly — but that's the point: volume across genres is what makes them bridges. Degree and betweenness agree here.
- **Causation?** No causal claim. Everything is association; the regression controls for confounding *between roles* but not for the artist's pre-existing fame.
- **Sample?** 189 seed artists, ~5,800 songs, stratified by popularity so it isn't only hits.

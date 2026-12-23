# Paper-trading grades (DraftKings)

Before Nov 5, 2026 the live ratings ignored this season's games (bug), so Nov 1-5 games were priced on preseason ratings alone. Break-even at -110 is 52.4%.

## Spread bets at the line on offer when flagged

The first time the model is N+ pts off DraftKings' then-current line, bet the model's side at that line. "Line moved our way" is closing-line value: the best early sign of a real edge, far less noisy than the record. This season lines drift ~0.35 pts toward underdogs on their own from first posting to close (none in 2020-26), so the favorite/underdog split matters.

### Forward test (games from 2026-12-12; rule fixed Dec 11)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 11 | 4-7 (36.4%) | +0.09 | 50.3% |
|   of which: DraftKings jumped 2+ pts against our side in one step (6 h before the flag) | 3 | 2-1 (66.7%) | +0.67 | 52.2% |
|   of which: biggest step against was 1 pt (ordinary movement) | 6 | 2-4 (33.3%) | -0.50 | 48.3% |
|   of which: no step against | 2 | 0-2 (0.0%) | +1.00 | 53.4% |
|   of which: our side's star missed its last game | 2 | 1-1 (50.0%) | +0.00 | 50.0% |
| Rule play involving a NY school (not bettable in NY) | 3 | 3-0 (100.0%) | +1.00 | 53.3% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 6 | 3-3 (50.0%) | +1.33 | 54.4% |
| Underdog, 5+ pts, a team with under 4 games | 0 | - | - | - |
| All 4+ flags | 64 | 25-39 (39.1%) | +0.67 | 52.2% |
| Underdog, 4+ pts (first candidate) | 44 | 20-24 (45.5%) | +0.82 | 52.7% |
| Favorite, 4+ pts | 20 | 5-15 (25.0%) | +0.35 | 51.2% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 3 | 0-3 (0.0%) | +1.00 | 53.4% |
| Rule, 2026-12 | 11 | 4-7 (36.4%) | +0.09 | 50.3% |

Stakes: a flat 1 unit on every play, at the DraftKings line when flagged, at -110. (Until Dec 22 this table used 1.5 units at 6-8 pts of edge and 2 at 8+.) Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 11u | -3.4u (-30.6%) | -0.4u (-4.0%) |
| Tracked favorites, same filters | 6u | -0.3u (-4.5%) | +0.2u (+3.9%) |

### Nov 6 - Dec 11 (the games the rule was found on: in-sample)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 75 | 46-29 (61.3%) | +1.75 | 55.8% |
|   of which: DraftKings jumped 2+ pts against our side in one step (6 h before the flag) | 10 | 5-5 (50.0%) | +1.60 | 55.3% |
|   of which: biggest step against was 1 pt (ordinary movement) | 22 | 16-6 (72.7%) | +0.86 | 52.9% |
|   of which: no step against | 43 | 25-18 (58.1%) | +2.23 | 57.4% |
|   of which: our side's star missed its last game | 2 | 1-1 (50.0%) | +1.50 | 55.0% |
| Rule play involving a NY school (not bettable in NY) | 8 | 6-2 (75.0%) | +1.88 | 56.2% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 34 | 15-19 (44.1%) | -0.15 | 49.5% |
| Underdog, 5+ pts, a team with under 4 games | 62 | 30-32 (48.4%) | +0.90 | 53.0% |
| All 4+ flags | 364 | 190-174 (52.2%) | +0.77 | 52.6% |
| Underdog, 4+ pts (first candidate) | 238 | 128-110 (53.8%) | +1.07 | 53.6% |
| Favorite, 4+ pts | 126 | 62-64 (49.2%) | +0.21 | 50.7% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 7 | 2-5 (28.6%) | +0.43 | 51.4% |
| Rule, 2026-11 | 53 | 29-24 (54.7%) | +1.91 | 56.3% |
| Rule, 2026-12 | 22 | 17-5 (77.3%) | +1.36 | 54.6% |

Stakes: a flat 1 unit on every play, at the DraftKings line when flagged, at -110. (Until Dec 22 this table used 1.5 units at 6-8 pts of edge and 2 at 8+.) Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 75u | +12.8u (+17.1%) | +4.9u (+6.5%) |
| Tracked favorites, same filters | 34u | -5.4u (-15.8%) | -1.9u (-5.5%) |


### Shadow model v2 vs live v1 (games from 2026-12-17; v2 logged only, never alerted)

v2 = half of each team's 3-point shooting luck removed + a back-to-back rest term; its totals come from a separate fit with faster-moving pace ratings (params_v2.json). Backtest 2020-26: extra error vs the close 0.176 -> 0.129 pts/game (spreads), 0.242 -> 0.156 (totals).

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| Rule plays, v1 (live) | 4 | 1-3 (25.0%) | -0.25 | 49.1% |
| Rule plays, v2 (shadow) | 3 | 0-3 (0.0%) | +0.00 | 50.0% |
|   v2 only (v1 didn't flag) | 1 | 0-1 (0.0%) | +1.00 | 53.4% |
|   v1 only (v2 didn't flag) | 2 | 1-1 (50.0%) | +1.50 | 55.0% |
| Totals 6+ off DraftKings, v1 | 33 | 17-16 (51.5%) | +1.06 | 52.5% |
| Totals 6+ off DraftKings, v2 | 17 | 5-12 (29.4%) | +0.82 | 51.9% |

Every finished game since v2 started, each model's last pregame number (same games). Lower is better; positive difference = v2 better; t of 2+ is a clear difference.

| Average distance | Games | v1 | v2 | v1 minus v2 |
| --- | --- | --- | --- | --- |
| Spread: model to DraftKings close | 209 | 1.91 | 1.62 | +0.29 (t 4.5) |
| Spread: model to final margin | 209 | 11.13 | 11.15 | -0.02 (t -0.2) |
| Total: model to DraftKings close | 209 | 2.52 | 1.99 | +0.53 (t 5.7) |
| Total: model to final total | 209 | 13.90 | 13.87 | +0.03 (t 0.3) |

### Watch: fade the team whose star missed its last game (not played)

Star = top player by minutes, 28+ mpg, 18%+ of team points; bet against his team at DraftKings' opener / close. 2014-26: 27%+ stars 64.5% vs the open, 58.8% vs the close (all stars 54.7% / 52.5%). Tracked from 2026-12-23; earlier games are a look back.

| Games | Fades | vs DK open | vs DK close | Close moved toward the fade |
| --- | --- | --- | --- | --- |
| From 2026-12-23, star 27%+ of points | 0 | - | - | - |
| From 2026-12-23, all stars | 0 | - | - | - |
| Look back (before 2026-12-23), star 27%+ | 4 | 2-2 (50.0%) | 2-2 (50.0%) | +0.50 |
| Look back (before 2026-12-23), all stars | 77 | 37-40 (48.1%) | 41-36 (53.2%) | +0.44 |


### 30-day tempo totals (games from 2026-12-19; logged only, never alerted)

v2's totals with faster-fading tempo: a game's weight halves every 30 days, last season counts as 2.5 games (params_t30.json). Backtest 2020-26: extra totals error vs the close 0.156 -> 0.130 pts/game; no gain in November, most from January on. Spreads are not affected.

Same 163 finished games for all three, last pregame number. Lower is better.

| Totals | Distance to DraftKings close | Extra error vs the close | 6+ off DraftKings | Line moved our way (pts) |
| --- | --- | --- | --- | --- |
| v1 | 2.56 | +0.31 | 14-16 (46.7%) | +1.30 |
| v2 | 1.98 | +0.41 | 3-12 (20.0%) | +1.07 |
| 30-day tempo | 2.01 | +0.43 | 5-9 (35.7%) | +1.21 |

30-day tempo better than v2 by -0.019 pts/game (t -0.2; 2+ is a clear difference).

Games graded: 2129 (2026-11-01 to 2026-12-21)

## Spreads

Mean absolute error, 2129 games: model 9.75, DraftKings close 9.38, open 9.51
Model minus close, average: -0.03

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 598-569 (51.2%) | 588-579 (50.4%) | 423 of 814 that moved |
| 2-4 pts | 311-341 (47.7%) | 334-321 (51.0%) | 287 of 472 that moved |
| 4-6 pts | 101-125 (44.7%) | 115-105 (52.3%) | 109 of 164 that moved |
| 6+ pts | 35-47 (42.7%) | 40-42 (48.8%) | 53 of 70 that moved |
| 2+ pts | 447-513 (46.6%) | 489-468 (51.1%) | 449 of 706 that moved |
| 4+ pts | 136-172 (44.2%) | 155-147 (51.3%) | 162 of 234 that moved |

## Totals

Mean absolute error, 2129 games: model 13.59, DraftKings close 13.16, open 13.38
Model minus close, average: -0.43

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 411-428 (49.0%) | 442-439 (50.2%) | 371 of 729 that moved |
| 2-4 pts | 351-274 (56.2%) | 336-345 (49.3%) | 316 of 572 that moved |
| 4-6 pts | 182-195 (48.3%) | 166-155 (51.7%) | 150 of 275 that moved |
| 6+ pts | 139-147 (48.6%) | 125-116 (51.9%) | 110 of 202 that moved |
| 2+ pts | 672-616 (52.2%) | 627-616 (50.4%) | 576 of 1049 that moved |
| 4+ pts | 321-342 (48.4%) | 291-271 (51.8%) | 260 of 477 that moved |

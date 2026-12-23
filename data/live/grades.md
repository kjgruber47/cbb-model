# Paper-trading grades (DraftKings)

Before Nov 5, 2026 the live ratings ignored this season's games (bug), so Nov 1-5 games were priced on preseason ratings alone. Break-even at -110 is 52.4%.

## Spread bets at the line on offer when flagged

The first time the model is N+ pts off DraftKings' then-current line, bet the model's side at that line. "Line moved our way" is closing-line value: the best early sign of a real edge, far less noisy than the record. This season lines drift ~0.35 pts toward underdogs on their own from first posting to close (none in 2020-26), so the favorite/underdog split matters.

### Forward test (games from 2026-12-12; rule fixed Dec 11)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 10 | 4-6 (40.0%) | +0.00 | 50.0% |
|   of which: DraftKings jumped 2+ pts against our side in one step (6 h before the flag) | 3 | 2-1 (66.7%) | +0.67 | 52.2% |
|   of which: biggest step against was 1 pt (ordinary movement) | 5 | 2-3 (40.0%) | -0.80 | 47.3% |
|   of which: no step against | 2 | 0-2 (0.0%) | +1.00 | 53.4% |
|   of which: our side's star missed its last game | 2 | 1-1 (50.0%) | +0.00 | 50.0% |
| Rule play involving a NY school (not bettable in NY) | 3 | 3-0 (100.0%) | +1.00 | 53.3% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 6 | 3-3 (50.0%) | +1.33 | 54.4% |
| Underdog, 5+ pts, a team with under 4 games | 0 | - | - | - |
| All 4+ flags | 63 | 25-38 (39.7%) | +0.67 | 52.2% |
| Underdog, 4+ pts (first candidate) | 44 | 20-24 (45.5%) | +0.82 | 52.7% |
| Favorite, 4+ pts | 19 | 5-14 (26.3%) | +0.32 | 51.1% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 3 | 0-3 (0.0%) | +1.00 | 53.4% |
| Rule, 2026-12 | 10 | 4-6 (40.0%) | +0.00 | 50.0% |

Stakes: 1 unit at 5-6 pts of edge, 1.5 at 6-8, 2 at 8+ (edge at the DraftKings line when flagged), at -110. Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 10.5u | -2.9u (-27.3%) | -0.4u (-4.0%) |
| Tracked favorites, same filters | 7u | -0.3u (-4.5%) | +0.3u (+5.0%) |

### Nov 6 - Dec 11 (the games the rule was found on: in-sample)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 76 | 47-29 (61.8%) | +1.82 | 56.0% |
|   of which: DraftKings jumped 2+ pts against our side in one step (6 h before the flag) | 10 | 5-5 (50.0%) | +1.30 | 54.3% |
|   of which: biggest step against was 1 pt (ordinary movement) | 24 | 17-7 (70.8%) | +1.04 | 53.5% |
|   of which: no step against | 42 | 25-17 (59.5%) | +2.38 | 57.9% |
|   of which: our side's star missed its last game | 2 | 1-1 (50.0%) | +1.50 | 55.0% |
| Rule play involving a NY school (not bettable in NY) | 8 | 6-2 (75.0%) | +1.88 | 56.2% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 33 | 15-18 (45.5%) | -0.15 | 49.5% |
| Underdog, 5+ pts, a team with under 4 games | 62 | 30-32 (48.4%) | +0.90 | 53.0% |
| All 4+ flags | 366 | 191-175 (52.2%) | +0.78 | 52.6% |
| Underdog, 4+ pts (first candidate) | 239 | 128-111 (53.6%) | +1.06 | 53.5% |
| Favorite, 4+ pts | 127 | 63-64 (49.6%) | +0.25 | 50.8% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 7 | 2-5 (28.6%) | +0.43 | 51.4% |
| Rule, 2026-11 | 53 | 29-24 (54.7%) | +1.94 | 56.4% |
| Rule, 2026-12 | 23 | 18-5 (78.3%) | +1.52 | 55.1% |

Stakes: 1 unit at 5-6 pts of edge, 1.5 at 6-8, 2 at 8+ (edge at the DraftKings line when flagged), at -110. Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 92.5u | +14.4u (+15.6%) | +7.2u (+7.8%) |
| Tracked favorites, same filters | 35u | -4.5u (-12.7%) | -1.9u (-5.5%) |


### Shadow model v2 vs live v1 (games from 2026-12-17; v2 logged only, never alerted)

v2 = half of each team's 3-point shooting luck removed + a back-to-back rest term; its totals come from a separate fit with faster-moving pace ratings (params_v2.json). Backtest 2020-26: extra error vs the close 0.176 -> 0.129 pts/game (spreads), 0.242 -> 0.156 (totals).

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| Rule plays, v1 (live) | 4 | 1-3 (25.0%) | -0.25 | 49.1% |
| Rule plays, v2 (shadow) | 3 | 0-3 (0.0%) | +0.00 | 50.0% |
|   v2 only (v1 didn't flag) | 1 | 0-1 (0.0%) | +1.00 | 53.4% |
|   v1 only (v2 didn't flag) | 2 | 1-1 (50.0%) | +1.50 | 55.0% |
| Totals 6+ off DraftKings, v1 | 33 | 17-16 (51.5%) | +1.09 | 52.6% |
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
| v1 | 2.56 | +0.31 | 14-16 (46.7%) | +1.33 |
| v2 | 1.98 | +0.41 | 3-12 (20.0%) | +1.07 |
| 30-day tempo | 2.01 | +0.43 | 5-9 (35.7%) | +1.14 |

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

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
| Rule play involving a NY school (not bettable in NY) | 3 | 3-0 (100.0%) | +1.00 | 53.3% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 4 | 3-1 (75.0%) | +2.25 | 57.5% |
| Underdog, 5+ pts, a team with under 4 games | 0 | - | - | - |
| All 4+ flags | 57 | 25-32 (43.9%) | +0.72 | 52.4% |
| Underdog, 4+ pts (first candidate) | 41 | 19-22 (46.3%) | +0.78 | 52.6% |
| Favorite, 4+ pts | 16 | 6-10 (37.5%) | +0.56 | 51.9% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 2 | 0-2 (0.0%) | +1.50 | 55.0% |
| Rule, 2026-12 | 10 | 4-6 (40.0%) | +0.00 | 50.0% |

Stakes: 1 unit at 5-6 pts of edge, 1.5 at 6-8, 2 at 8+ (edge at the DraftKings line when flagged), at -110. Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 10.5u | -2.9u (-27.3%) | -0.4u (-4.0%) |
| Tracked favorites, same filters | 5u | +1.7u (+33.6%) | +0.5u (+10.0%) |

### Nov 6 - Dec 11 (the games the rule was found on: in-sample)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 76 | 47-29 (61.8%) | +1.82 | 56.0% |
|   of which: DraftKings jumped 2+ pts against our side in one step (6 h before the flag) | 10 | 5-5 (50.0%) | +1.30 | 54.3% |
|   of which: biggest step against was 1 pt (ordinary movement) | 24 | 17-7 (70.8%) | +1.04 | 53.5% |
|   of which: no step against | 42 | 25-17 (59.5%) | +2.38 | 57.9% |
| Rule play involving a NY school (not bettable in NY) | 8 | 6-2 (75.0%) | +1.88 | 56.2% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 33 | 15-18 (45.5%) | -0.15 | 49.5% |
| Underdog, 5+ pts, a team with under 4 games | 62 | 30-32 (48.4%) | +0.90 | 53.0% |
| All 4+ flags | 366 | 192-174 (52.5%) | +0.78 | 52.6% |
| Underdog, 4+ pts (first candidate) | 239 | 129-110 (54.0%) | +1.07 | 53.5% |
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
| Totals 6+ off DraftKings, v1 | 25 | 13-12 (52.0%) | +1.12 | 52.6% |
| Totals 6+ off DraftKings, v2 | 13 | 5-8 (38.5%) | +0.92 | 52.2% |

Every finished game since v2 started, each model's last pregame number (same games). Lower is better; positive difference = v2 better; t of 2+ is a clear difference.

| Average distance | Games | v1 | v2 | v1 minus v2 |
| --- | --- | --- | --- | --- |
| Spread: model to DraftKings close | 162 | 1.98 | 1.62 | +0.36 (t 4.9) |
| Spread: model to final margin | 162 | 11.47 | 11.59 | -0.11 (t -1.2) |
| Total: model to DraftKings close | 162 | 2.48 | 2.01 | +0.47 (t 4.3) |
| Total: model to final total | 162 | 14.28 | 14.18 | +0.10 (t 0.8) |

### 30-day tempo totals (games from 2026-12-19; logged only, never alerted)

v2's totals with faster-fading tempo: a game's weight halves every 30 days, last season counts as 2.5 games (params_t30.json). Backtest 2020-26: extra totals error vs the close 0.156 -> 0.130 pts/game; no gain in November, most from January on. Spreads are not affected.

Same 116 finished games for all three, last pregame number. Lower is better.

| Totals | Distance to DraftKings close | Extra error vs the close | 6+ off DraftKings | Line moved our way (pts) |
| --- | --- | --- | --- | --- |
| v1 | 2.51 | +0.42 | 10-12 (45.5%) | +1.45 |
| v2 | 1.99 | +0.47 | 3-8 (27.3%) | +1.27 |
| 30-day tempo | 1.99 | +0.52 | 2-6 (25.0%) | +1.62 |

30-day tempo better than v2 by -0.046 pts/game (t -0.5; 2+ is a clear difference).

Games graded: 2082 (2026-11-01 to 2026-12-20)

## Spreads

Mean absolute error, 2082 games: model 9.75, DraftKings close 9.39, open 9.52
Model minus close, average: -0.04

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 585-548 (51.6%) | 575-565 (50.4%) | 413 of 797 that moved |
| 2-4 pts | 309-334 (48.1%) | 328-313 (51.2%) | 283 of 464 that moved |
| 4-6 pts | 101-122 (45.3%) | 114-101 (53.0%) | 105 of 159 that moved |
| 6+ pts | 35-46 (43.2%) | 40-42 (48.8%) | 53 of 70 that moved |
| 2+ pts | 445-502 (47.0%) | 482-456 (51.4%) | 441 of 693 that moved |
| 4+ pts | 136-168 (44.7%) | 154-143 (51.9%) | 158 of 229 that moved |

## Totals

Mean absolute error, 2082 games: model 13.61, DraftKings close 13.17, open 13.40
Model minus close, average: -0.44

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 402-417 (49.1%) | 437-428 (50.5%) | 361 of 717 that moved |
| 2-4 pts | 339-270 (55.7%) | 325-335 (49.2%) | 306 of 557 that moved |
| 4-6 pts | 179-190 (48.5%) | 162-153 (51.4%) | 145 of 269 that moved |
| 6+ pts | 138-145 (48.8%) | 122-115 (51.5%) | 108 of 198 that moved |
| 2+ pts | 656-605 (52.0%) | 609-603 (50.2%) | 559 of 1024 that moved |
| 4+ pts | 317-335 (48.6%) | 284-268 (51.4%) | 253 of 467 that moved |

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
| Rule play involving a NY school (not bettable in NY) | 2 | 2-0 (100.0%) | +1.50 | 55.0% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 4 | 3-1 (75.0%) | +2.25 | 57.5% |
| Underdog, 5+ pts, a team with under 4 games | 0 | - | - | - |
| All 4+ flags | 54 | 22-32 (40.7%) | +0.70 | 52.4% |
| Underdog, 4+ pts (first candidate) | 38 | 16-22 (42.1%) | +0.76 | 52.6% |
| Favorite, 4+ pts | 16 | 6-10 (37.5%) | +0.56 | 51.9% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 2 | 0-2 (0.0%) | +1.50 | 55.1% |
| Rule, 2026-12 | 11 | 4-7 (36.4%) | +0.09 | 50.3% |

Stakes: 1 unit at 5-6 pts of edge, 1.5 at 6-8, 2 at 8+ (edge at the DraftKings line when flagged), at -110. Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 11.5u | -3.9u (-33.6%) | -0.4u (-3.4%) |
| Tracked favorites, same filters | 5u | +1.7u (+33.6%) | +0.5u (+10.1%) |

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
| All 4+ flags | 367 | 192-175 (52.3%) | +0.78 | 52.6% |
| Underdog, 4+ pts (first candidate) | 240 | 129-111 (53.8%) | +1.06 | 53.5% |
| Favorite, 4+ pts | 127 | 63-64 (49.6%) | +0.24 | 50.8% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 7 | 2-5 (28.6%) | +0.43 | 51.4% |
| Rule, 2026-11 | 53 | 29-24 (54.7%) | +1.94 | 56.4% |
| Rule, 2026-12 | 23 | 18-5 (78.3%) | +1.52 | 55.1% |

Stakes: 1 unit at 5-6 pts of edge, 1.5 at 6-8, 2 at 8+ (edge at the DraftKings line when flagged), at -110. Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 92.5u | +14.4u (+15.6%) | +7.3u (+7.8%) |
| Tracked favorites, same filters | 35u | -4.5u (-12.7%) | -1.9u (-5.5%) |


### Shadow model v2 vs live v1 (games from 2026-12-17; v2 logged only, never alerted)

v2 = half of each team's 3-point shooting luck removed + a back-to-back rest term; its totals come from a separate fit with faster-moving pace ratings (params_v2.json). Backtest 2020-26: extra error vs the close 0.176 -> 0.129 pts/game (spreads), 0.242 -> 0.156 (totals).

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| Rule plays, v1 (live) | 4 | 1-3 (25.0%) | -0.25 | 49.1% |
| Rule plays, v2 (shadow) | 2 | 0-2 (0.0%) | -0.50 | 48.3% |
|   v2 only (v1 didn't flag) | 0 | - | - | - |
|   v1 only (v2 didn't flag) | 2 | 1-1 (50.0%) | +1.50 | 55.0% |
| Totals 6+ off DraftKings, v1 | 19 | 11-8 (57.9%) | +0.89 | 52.1% |
| Totals 6+ off DraftKings, v2 | 9 | 4-5 (44.4%) | +0.89 | 52.1% |

Every finished game since v2 started, each model's last pregame number (same games). Lower is better; positive difference = v2 better; t of 2+ is a clear difference.

| Average distance | Games | v1 | v2 | v1 minus v2 |
| --- | --- | --- | --- | --- |
| Spread: model to DraftKings close | 129 | 1.95 | 1.60 | +0.35 (t 4.4) |
| Spread: model to final margin | 129 | 11.31 | 11.49 | -0.18 (t -1.9) |
| Total: model to DraftKings close | 129 | 2.49 | 2.06 | +0.44 (t 3.6) |
| Total: model to final total | 129 | 14.04 | 14.00 | +0.04 (t 0.3) |

### 30-day tempo totals (games from 2026-12-19; logged only, never alerted)

v2's totals with faster-fading tempo: a game's weight halves every 30 days, last season counts as 2.5 games (params_t30.json). Backtest 2020-26: extra totals error vs the close 0.156 -> 0.130 pts/game; no gain in November, most from January on. Spreads are not affected.

Same 83 finished games for all three, last pregame number. Lower is better.

| Totals | Distance to DraftKings close | Extra error vs the close | 6+ off DraftKings | Line moved our way (pts) |
| --- | --- | --- | --- | --- |
| v1 | 2.55 | +0.23 | 8-8 (50.0%) | +1.31 |
| v2 | 2.06 | +0.44 | 2-5 (28.6%) | +1.43 |
| 30-day tempo | 2.03 | +0.45 | 1-4 (20.0%) | +2.00 |

30-day tempo better than v2 by -0.006 pts/game (t -0.1; 2+ is a clear difference).

Games graded: 2049 (2026-11-01 to 2026-12-19)

## Spreads

Mean absolute error, 2049 games: model 9.71, DraftKings close 9.35, open 9.48
Model minus close, average: -0.05

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 580-535 (52.0%) | 565-556 (50.4%) | 403 of 781 that moved |
| 2-4 pts | 303-326 (48.2%) | 325-306 (51.5%) | 278 of 459 that moved |
| 4-6 pts | 100-122 (45.0%) | 112-99 (53.1%) | 103 of 157 that moved |
| 6+ pts | 35-46 (43.2%) | 40-42 (48.8%) | 53 of 70 that moved |
| 2+ pts | 438-494 (47.0%) | 477-447 (51.6%) | 434 of 686 that moved |
| 4+ pts | 135-168 (44.6%) | 152-141 (51.9%) | 156 of 227 that moved |

## Totals

Mean absolute error, 2049 games: model 13.59, DraftKings close 13.16, open 13.38
Model minus close, average: -0.45

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 390-413 (48.6%) | 430-418 (50.7%) | 356 of 709 that moved |
| 2-4 pts | 334-263 (55.9%) | 319-332 (49.0%) | 301 of 549 that moved |
| 4-6 pts | 179-187 (48.9%) | 161-151 (51.6%) | 142 of 266 that moved |
| 6+ pts | 137-144 (48.8%) | 122-111 (52.4%) | 105 of 195 that moved |
| 2+ pts | 650-594 (52.3%) | 602-594 (50.3%) | 548 of 1010 that moved |
| 4+ pts | 316-331 (48.8%) | 283-262 (51.9%) | 247 of 461 that moved |

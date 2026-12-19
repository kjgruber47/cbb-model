# Paper-trading grades (DraftKings)

Before Nov 5, 2026 the live ratings ignored this season's games (bug), so Nov 1-5 games were priced on preseason ratings alone. Break-even at -110 is 52.4%.

## Spread bets at the line on offer when flagged

The first time the model is N+ pts off DraftKings' then-current line, bet the model's side at that line. "Line moved our way" is closing-line value: the best early sign of a real edge, far less noisy than the record. This season lines drift ~0.35 pts toward underdogs on their own from first posting to close (none in 2020-26), so the favorite/underdog split matters.

### Forward test (games from 2026-12-12; rule fixed Dec 11)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 8 | 4-4 (50.0%) | +0.62 | 52.1% |
|   of which: DraftKings jumped 2+ pts against our side in one step (6 h before the flag) | 3 | 2-1 (66.7%) | +0.67 | 52.2% |
|   of which: biggest step against was 1 pt (ordinary movement) | 3 | 2-1 (66.7%) | +0.33 | 51.1% |
|   of which: no step against | 2 | 0-2 (0.0%) | +1.00 | 53.4% |
| Rule play involving a NY school (not bettable in NY) | 2 | 2-0 (100.0%) | +1.50 | 55.1% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 3 | 2-1 (66.7%) | +3.00 | 60.1% |
| Underdog, 5+ pts, a team with under 4 games | 0 | - | - | - |
| All 4+ flags | 39 | 15-24 (38.5%) | +0.87 | 53.0% |
| Underdog, 4+ pts (first candidate) | 27 | 11-16 (40.7%) | +0.93 | 53.1% |
| Favorite, 4+ pts | 12 | 4-8 (33.3%) | +0.75 | 52.5% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 1 | 0-1 (0.0%) | +1.00 | 53.4% |
| Rule, 2026-12 | 8 | 4-4 (50.0%) | +0.62 | 52.1% |

Stakes: 1 unit at 5-6 pts of edge, 1.5 at 6-8, 2 at 8+ (edge at the DraftKings line when flagged), at -110. Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 8.5u | -0.9u (-10.2%) | +0.0u (+0.0%) |
| Tracked favorites, same filters | 4u | +0.8u (+19.3%) | +0.6u (+13.9%) |

### Nov 6 - Dec 11 (the games the rule was found on: in-sample)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 76 | 47-29 (61.8%) | +1.80 | 56.0% |
|   of which: DraftKings jumped 2+ pts against our side in one step (6 h before the flag) | 10 | 5-5 (50.0%) | +1.00 | 53.4% |
|   of which: biggest step against was 1 pt (ordinary movement) | 25 | 18-7 (72.0%) | +1.12 | 53.8% |
|   of which: no step against | 41 | 24-17 (58.5%) | +2.41 | 58.1% |
| Rule play involving a NY school (not bettable in NY) | 8 | 6-2 (75.0%) | +1.88 | 56.3% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 33 | 15-18 (45.5%) | -0.15 | 49.5% |
| Underdog, 5+ pts, a team with under 4 games | 62 | 30-32 (48.4%) | +0.90 | 53.0% |
| All 4+ flags | 364 | 190-174 (52.2%) | +0.76 | 52.5% |
| Underdog, 4+ pts (first candidate) | 237 | 128-109 (54.0%) | +1.06 | 53.6% |
| Favorite, 4+ pts | 127 | 62-65 (48.8%) | +0.18 | 50.6% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 7 | 2-5 (28.6%) | +0.43 | 51.5% |
| Rule, 2026-11 | 53 | 29-24 (54.7%) | +1.92 | 56.4% |
| Rule, 2026-12 | 23 | 18-5 (78.3%) | +1.52 | 55.1% |

Stakes: 1 unit at 5-6 pts of edge, 1.5 at 6-8, 2 at 8+ (edge at the DraftKings line when flagged), at -110. Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 92.5u | +14.4u (+15.6%) | +7.3u (+7.9%) |
| Tracked favorites, same filters | 35u | -4.5u (-12.7%) | -1.9u (-5.5%) |


### Shadow model v2 vs live v1 (games from 2026-12-17; v2 logged only, never alerted)

v2 = half of each team's 3-point shooting luck removed + a back-to-back rest term; its totals come from a separate fit with faster-moving pace ratings (params_v2.json). Backtest 2020-26: extra error vs the close 0.176 -> 0.129 pts/game (spreads), 0.242 -> 0.156 (totals).

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| Rule plays, v1 (live) | 1 | 1-0 (100.0%) | +3.00 | 60.2% |
| Rule plays, v2 (shadow) | 0 | - | - | - |
|   v2 only (v1 didn't flag) | 0 | - | - | - |
|   v1 only (v2 didn't flag) | 1 | 1-0 (100.0%) | +3.00 | 60.2% |
| Totals 6+ off DraftKings, v1 | 1 | 1-0 (100.0%) | -4.00 | 40.6% |
| Totals 6+ off DraftKings, v2 | 0 | - | - | - |

Every finished game since v2 started, each model's last pregame number (same games). Lower is better; positive difference = v2 better; t of 2+ is a clear difference.

| Average distance | Games | v1 | v2 | v1 minus v2 |
| --- | --- | --- | --- | --- |
| Spread: model to DraftKings close | 14 | 2.11 | 2.05 | +0.06 (t 0.2) |
| Spread: model to final margin | 14 | 14.14 | 14.56 | -0.42 (t -2.0) |
| Total: model to DraftKings close | 14 | 2.60 | 1.96 | +0.64 (t 1.3) |
| Total: model to final total | 14 | 11.15 | 11.18 | -0.02 (t -0.1) |

### 30-day tempo totals (games from 2026-12-19; logged only, never alerted)

v2's totals with faster-fading tempo: a game's weight halves every 30 days, last season counts as 2.5 games (params_t30.json). Backtest 2020-26: extra totals error vs the close 0.156 -> 0.130 pts/game; no gain in November, most from January on. Spreads are not affected.

No finished games yet.

Games graded: 1934 (2026-11-01 to 2026-12-17)

## Spreads

Mean absolute error, 1934 games: model 9.64, DraftKings close 9.26, open 9.40
Model minus close, average: -0.06

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 551-499 (52.5%) | 526-515 (50.5%) | 375 of 726 that moved |
| 2-4 pts | 281-307 (47.8%) | 311-293 (51.5%) | 271 of 443 that moved |
| 4-6 pts | 96-119 (44.7%) | 109-94 (53.7%) | 99 of 150 that moved |
| 6+ pts | 35-44 (44.3%) | 40-42 (48.8%) | 53 of 70 that moved |
| 2+ pts | 412-470 (46.7%) | 460-429 (51.7%) | 423 of 663 that moved |
| 4+ pts | 131-163 (44.6%) | 149-136 (52.3%) | 152 of 220 that moved |

## Totals

Mean absolute error, 1934 games: model 13.54, DraftKings close 13.10, open 13.32
Model minus close, average: -0.48

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 371-381 (49.3%) | 407-399 (50.5%) | 333 of 672 that moved |
| 2-4 pts | 315-239 (56.9%) | 293-308 (48.8%) | 277 of 514 that moved |
| 4-6 pts | 174-181 (49.0%) | 157-142 (52.5%) | 137 of 254 that moved |
| 6+ pts | 131-140 (48.3%) | 115-108 (51.6%) | 97 of 185 that moved |
| 2+ pts | 620-560 (52.5%) | 565-558 (50.3%) | 511 of 953 that moved |
| 4+ pts | 305-321 (48.7%) | 272-250 (52.1%) | 234 of 439 that moved |

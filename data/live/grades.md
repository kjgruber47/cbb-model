# Paper-trading grades (DraftKings)

Before Nov 5, 2026 the live ratings ignored this season's games (bug), so Nov 1-5 games were priced on preseason ratings alone. Break-even at -110 is 52.4%.

## Spread bets at the line on offer when flagged

The first time the model is N+ pts off DraftKings' then-current line, bet the model's side at that line. "Line moved our way" is closing-line value: the best early sign of a real edge, far less noisy than the record. This season lines drift ~0.35 pts toward underdogs on their own from first posting to close (none in 2020-26), so the favorite/underdog split matters.

### Forward test (games from 2026-12-12; rule fixed Dec 11)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 9 | 4-5 (44.4%) | +0.56 | 51.9% |
|   of which: DraftKings jumped 2+ pts against our side in one step (6 h before the flag) | 3 | 2-1 (66.7%) | +0.67 | 52.2% |
|   of which: biggest step against was 1 pt (ordinary movement) | 4 | 2-2 (50.0%) | +0.25 | 50.9% |
|   of which: no step against | 2 | 0-2 (0.0%) | +1.00 | 53.4% |
| Rule play involving a NY school (not bettable in NY) | 2 | 2-0 (100.0%) | +1.50 | 55.1% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 4 | 3-1 (75.0%) | +2.25 | 57.6% |
| Underdog, 5+ pts, a team with under 4 games | 0 | - | - | - |
| All 4+ flags | 42 | 16-26 (38.1%) | +0.81 | 52.7% |
| Underdog, 4+ pts (first candidate) | 29 | 11-18 (37.9%) | +0.90 | 53.0% |
| Favorite, 4+ pts | 13 | 5-8 (38.5%) | +0.62 | 52.1% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 2 | 0-2 (0.0%) | +1.50 | 55.1% |
| Rule, 2026-12 | 9 | 4-5 (44.4%) | +0.56 | 51.9% |

Stakes: 1 unit at 5-6 pts of edge, 1.5 at 6-8, 2 at 8+ (edge at the DraftKings line when flagged), at -110. Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 9.5u | -1.9u (-19.6%) | -0.0u (-0.5%) |
| Tracked favorites, same filters | 5u | +1.7u (+33.6%) | +0.5u (+10.2%) |

### Nov 6 - Dec 11 (the games the rule was found on: in-sample)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 76 | 47-29 (61.8%) | +1.80 | 56.0% |
|   of which: DraftKings jumped 2+ pts against our side in one step (6 h before the flag) | 10 | 5-5 (50.0%) | +1.30 | 54.4% |
|   of which: biggest step against was 1 pt (ordinary movement) | 24 | 17-7 (70.8%) | +1.04 | 53.5% |
|   of which: no step against | 42 | 25-17 (59.5%) | +2.36 | 57.9% |
| Rule play involving a NY school (not bettable in NY) | 8 | 6-2 (75.0%) | +1.88 | 56.3% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 33 | 15-18 (45.5%) | -0.15 | 49.5% |
| Underdog, 5+ pts, a team with under 4 games | 62 | 30-32 (48.4%) | +0.90 | 53.0% |
| All 4+ flags | 365 | 191-174 (52.3%) | +0.76 | 52.6% |
| Underdog, 4+ pts (first candidate) | 239 | 129-110 (54.0%) | +1.05 | 53.5% |
| Favorite, 4+ pts | 126 | 62-64 (49.2%) | +0.21 | 50.7% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 7 | 2-5 (28.6%) | +0.43 | 51.4% |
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
| Rule plays, v1 (live) | 2 | 1-1 (50.0%) | +1.50 | 55.1% |
| Rule plays, v2 (shadow) | 0 | - | - | - |
|   v2 only (v1 didn't flag) | 0 | - | - | - |
|   v1 only (v2 didn't flag) | 2 | 1-1 (50.0%) | +1.50 | 55.1% |
| Totals 6+ off DraftKings, v1 | 3 | 3-0 (100.0%) | -1.33 | 46.9% |
| Totals 6+ off DraftKings, v2 | 2 | 2-0 (100.0%) | -1.00 | 47.6% |

Every finished game since v2 started, each model's last pregame number (same games). Lower is better; positive difference = v2 better; t of 2+ is a clear difference.

| Average distance | Games | v1 | v2 | v1 minus v2 |
| --- | --- | --- | --- | --- |
| Spread: model to DraftKings close | 46 | 1.93 | 1.62 | +0.32 (t 2.4) |
| Spread: model to final margin | 46 | 11.67 | 11.83 | -0.15 (t -1.1) |
| Total: model to DraftKings close | 46 | 2.39 | 2.05 | +0.34 (t 1.5) |
| Total: model to final total | 46 | 16.59 | 16.09 | +0.49 (t 2.0) |

### 30-day tempo totals (games from 2026-12-19; logged only, never alerted)

v2's totals with faster-fading tempo: a game's weight halves every 30 days, last season counts as 2.5 games (params_t30.json). Backtest 2020-26: extra totals error vs the close 0.156 -> 0.130 pts/game; no gain in November, most from January on. Spreads are not affected.

No finished games yet.

Games graded: 1966 (2026-11-01 to 2026-12-18)

## Spreads

Mean absolute error, 1966 games: model 9.65, DraftKings close 9.28, open 9.42
Model minus close, average: -0.06

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 557-511 (52.2%) | 534-529 (50.2%) | 384 of 742 that moved |
| 2-4 pts | 289-311 (48.2%) | 316-298 (51.5%) | 274 of 450 that moved |
| 4-6 pts | 97-120 (44.7%) | 109-94 (53.7%) | 99 of 150 that moved |
| 6+ pts | 35-44 (44.3%) | 40-42 (48.8%) | 53 of 70 that moved |
| 2+ pts | 421-475 (47.0%) | 465-434 (51.7%) | 426 of 670 that moved |
| 4+ pts | 132-164 (44.6%) | 149-136 (52.3%) | 152 of 220 that moved |

## Totals

Mean absolute error, 1966 games: model 13.63, DraftKings close 13.19, open 13.40
Model minus close, average: -0.48

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 378-389 (49.3%) | 412-406 (50.4%) | 339 of 682 that moved |
| 2-4 pts | 318-249 (56.1%) | 298-318 (48.4%) | 284 of 521 that moved |
| 4-6 pts | 175-182 (49.0%) | 160-144 (52.6%) | 140 of 259 that moved |
| 6+ pts | 133-140 (48.7%) | 115-108 (51.6%) | 97 of 185 that moved |
| 2+ pts | 626-571 (52.3%) | 573-570 (50.1%) | 521 of 965 that moved |
| 4+ pts | 308-322 (48.9%) | 275-252 (52.2%) | 237 of 444 that moved |

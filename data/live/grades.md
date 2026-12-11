# Paper-trading grades (DraftKings)

Before Nov 5, 2026 the live ratings ignored this season's games (bug), so Nov 1-5 games were priced on preseason ratings alone. Break-even at -110 is 52.4%.

## Spread bets at the line on offer when flagged

The first time the model is N+ pts off DraftKings' then-current line, bet the model's side at that line. "Line moved our way" is closing-line value: the best early sign of a real edge, far less noisy than the record. This season lines drift ~0.35 pts toward underdogs on their own from first posting to close (none in 2020-26), so the favorite/underdog split matters.

### Forward test (games from 2026-12-12; rule fixed Dec 11)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 0 | - | - | - |
| Rule play involving a NY school (not bettable in NY) | 0 | - | - | - |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 0 | - | - | - |
| Underdog, 5+ pts, a team with under 4 games | 0 | - | - | - |
| All 4+ flags | 0 | - | - | - |
| Underdog, 4+ pts (first candidate) | 0 | - | - | - |
| Favorite, 4+ pts | 0 | - | - | - |

Stakes: 1 unit at 5-6 pts of edge, 1.5 at 6-8, 2 at 8+ (edge at the DraftKings line when flagged), at -110. Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 0 | - | - | - |
| Tracked favorites, same filters | 0 | - | - | - |

### Nov 6 - Dec 11 (the games the rule was found on: in-sample)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 75 | 46-29 (61.3%) | +1.83 | 56.1% |
| Rule play involving a NY school (not bettable in NY) | 8 | 6-2 (75.0%) | +1.88 | 56.3% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 33 | 15-18 (45.5%) | -0.15 | 49.5% |
| Underdog, 5+ pts, a team with under 4 games | 62 | 30-32 (48.4%) | +0.90 | 53.0% |
| All 4+ flags | 362 | 190-172 (52.5%) | +0.78 | 52.6% |
| Underdog, 4+ pts (first candidate) | 238 | 128-110 (53.8%) | +1.06 | 53.5% |
| Favorite, 4+ pts | 124 | 62-62 (50.0%) | +0.24 | 50.8% |
| Rule, 2026-11 | 53 | 29-24 (54.7%) | +1.94 | 56.5% |
| Rule, 2026-12 | 22 | 17-5 (77.3%) | +1.55 | 55.2% |

Stakes: 1 unit at 5-6 pts of edge, 1.5 at 6-8, 2 at 8+ (edge at the DraftKings line when flagged), at -110. Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 91.5u | +13.5u (+14.7%) | +7.3u (+8.0%) |
| Tracked favorites, same filters | 35u | -4.5u (-12.7%) | -1.9u (-5.5%) |

Games graded: 1697 (2026-11-01 to 2026-12-10)

## Spreads

Mean absolute error, 1697 games: model 9.68, DraftKings close 9.31, open 9.45
Model minus close, average: -0.06

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 485-426 (53.2%) | 460-444 (50.9%) | 325 of 626 that moved |
| 2-4 pts | 243-266 (47.7%) | 273-252 (52.0%) | 235 of 388 that moved |
| 4-6 pts | 88-109 (44.7%) | 99-87 (53.2%) | 87 of 136 that moved |
| 6+ pts | 35-43 (44.9%) | 38-41 (48.1%) | 51 of 67 that moved |
| 2+ pts | 366-418 (46.7%) | 410-380 (51.9%) | 373 of 591 that moved |
| 4+ pts | 123-152 (44.7%) | 137-128 (51.7%) | 138 of 203 that moved |

## Totals

Mean absolute error, 1697 games: model 13.50, DraftKings close 13.03, open 13.26
Model minus close, average: -0.57

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 317-325 (49.4%) | 344-341 (50.2%) | 277 of 577 that moved |
| 2-4 pts | 278-208 (57.2%) | 245-278 (46.8%) | 241 of 451 that moved |
| 4-6 pts | 153-170 (47.4%) | 146-126 (53.7%) | 126 of 231 that moved |
| 6+ pts | 124-120 (50.8%) | 110-102 (51.9%) | 92 of 174 that moved |
| 2+ pts | 555-498 (52.7%) | 501-506 (49.8%) | 459 of 856 that moved |
| 4+ pts | 277-290 (48.9%) | 256-228 (52.9%) | 218 of 405 that moved |

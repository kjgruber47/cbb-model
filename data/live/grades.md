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
| Rule plays | 0 | - | - |
| Tracked favorites, same filters | 0 | - | - |

### Nov 6 - Dec 11 (the games the rule was found on: in-sample)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 75 | 46-29 (61.3%) | +1.77 | 55.9% |
| Rule play involving a NY school (not bettable in NY) | 8 | 6-2 (75.0%) | +1.88 | 56.3% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 33 | 15-18 (45.5%) | -0.15 | 49.5% |
| Underdog, 5+ pts, a team with under 4 games | 62 | 30-32 (48.4%) | +0.90 | 53.0% |
| All 4+ flags | 364 | 191-173 (52.5%) | +0.77 | 52.6% |
| Underdog, 4+ pts (first candidate) | 238 | 129-109 (54.2%) | +1.06 | 53.6% |
| Favorite, 4+ pts | 126 | 62-64 (49.2%) | +0.21 | 50.7% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 7 | 2-5 (28.6%) | +0.43 | 51.4% |
| Rule, 2026-11 | 53 | 29-24 (54.7%) | +1.94 | 56.5% |
| Rule, 2026-12 | 22 | 17-5 (77.3%) | +1.36 | 54.6% |

Stakes: 1 unit at 5-6 pts of edge, 1.5 at 6-8, 2 at 8+ (edge at the DraftKings line when flagged), at -110. Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 91.5u | +13.5u (+14.7%) | +7.1u (+7.7%) |
| Tracked favorites, same filters | 35u | -4.5u (-12.7%) | -1.9u (-5.5%) |

Games graded: 1711 (2026-11-01 to 2026-12-11)

## Spreads

Mean absolute error, 1711 games: model 9.67, DraftKings close 9.30, open 9.44
Model minus close, average: -0.07

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 489-430 (53.2%) | 461-449 (50.7%) | 326 of 630 that moved |
| 2-4 pts | 244-268 (47.7%) | 277-255 (52.1%) | 239 of 394 that moved |
| 4-6 pts | 90-110 (45.0%) | 100-87 (53.5%) | 88 of 137 that moved |
| 6+ pts | 35-43 (44.9%) | 38-41 (48.1%) | 51 of 67 that moved |
| 2+ pts | 369-421 (46.7%) | 415-383 (52.0%) | 378 of 598 that moved |
| 4+ pts | 125-153 (45.0%) | 138-128 (51.9%) | 139 of 204 that moved |

## Totals

Mean absolute error, 1711 games: model 13.53, DraftKings close 13.07, open 13.29
Model minus close, average: -0.56

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 322-329 (49.5%) | 349-344 (50.4%) | 282 of 583 that moved |
| 2-4 pts | 279-209 (57.2%) | 248-280 (47.0%) | 243 of 455 that moved |
| 4-6 pts | 153-170 (47.4%) | 146-126 (53.7%) | 126 of 231 that moved |
| 6+ pts | 125-122 (50.6%) | 110-103 (51.6%) | 92 of 175 that moved |
| 2+ pts | 557-501 (52.6%) | 504-509 (49.8%) | 461 of 861 that moved |
| 4+ pts | 278-292 (48.8%) | 256-229 (52.8%) | 218 of 406 that moved |

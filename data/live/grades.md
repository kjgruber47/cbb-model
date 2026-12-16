# Paper-trading grades (DraftKings)

Before Nov 5, 2026 the live ratings ignored this season's games (bug), so Nov 1-5 games were priced on preseason ratings alone. Break-even at -110 is 52.4%.

## Spread bets at the line on offer when flagged

The first time the model is N+ pts off DraftKings' then-current line, bet the model's side at that line. "Line moved our way" is closing-line value: the best early sign of a real edge, far less noisy than the record. This season lines drift ~0.35 pts toward underdogs on their own from first posting to close (none in 2020-26), so the favorite/underdog split matters.

### Forward test (games from 2026-12-12; rule fixed Dec 11)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 5 | 2-3 (40.0%) | +0.00 | 50.0% |
| Rule play involving a NY school (not bettable in NY) | 2 | 2-0 (100.0%) | +1.50 | 55.1% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 1 | 1-0 (100.0%) | +4.00 | 63.5% |
| Underdog, 5+ pts, a team with under 4 games | 0 | - | - | - |
| All 4+ flags | 27 | 12-15 (44.4%) | +0.96 | 53.3% |
| Underdog, 4+ pts (first candidate) | 21 | 9-12 (42.9%) | +0.90 | 53.1% |
| Favorite, 4+ pts | 6 | 3-3 (50.0%) | +1.17 | 54.0% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 0 | - | - | - |
| Rule, 2026-12 | 5 | 2-3 (40.0%) | +0.00 | 50.0% |

Stakes: 1 unit at 5-6 pts of edge, 1.5 at 6-8, 2 at 8+ (edge at the DraftKings line when flagged), at -110. Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 5u | -1.2u (-23.6%) | -0.2u (-4.5%) |
| Tracked favorites, same filters | 1u | +0.9u (+90.9%) | +0.2u (+21.1%) |

### Nov 6 - Dec 11 (the games the rule was found on: in-sample)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 76 | 47-29 (61.8%) | +1.82 | 56.1% |
| Rule play involving a NY school (not bettable in NY) | 8 | 6-2 (75.0%) | +1.88 | 56.3% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 33 | 15-18 (45.5%) | -0.15 | 49.5% |
| Underdog, 5+ pts, a team with under 4 games | 62 | 30-32 (48.4%) | +0.90 | 53.0% |
| All 4+ flags | 366 | 191-175 (52.2%) | +0.77 | 52.6% |
| Underdog, 4+ pts (first candidate) | 240 | 129-111 (53.8%) | +1.06 | 53.6% |
| Favorite, 4+ pts | 126 | 62-64 (49.2%) | +0.21 | 50.7% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 7 | 2-5 (28.6%) | +0.43 | 51.5% |
| Rule, 2026-11 | 53 | 29-24 (54.7%) | +1.94 | 56.5% |
| Rule, 2026-12 | 23 | 18-5 (78.3%) | +1.52 | 55.1% |

Stakes: 1 unit at 5-6 pts of edge, 1.5 at 6-8, 2 at 8+ (edge at the DraftKings line when flagged), at -110. Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 92.5u | +14.4u (+15.6%) | +7.4u (+8.0%) |
| Tracked favorites, same filters | 35u | -4.5u (-12.7%) | -1.9u (-5.5%) |

Games graded: 1876 (2026-11-01 to 2026-12-15)

## Spreads

Mean absolute error, 1876 games: model 9.60, DraftKings close 9.24, open 9.38
Model minus close, average: -0.07

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 540-480 (52.9%) | 508-500 (50.4%) | 360 of 697 that moved |
| 2-4 pts | 271-294 (48.0%) | 303-280 (52.0%) | 261 of 427 that moved |
| 4-6 pts | 94-116 (44.8%) | 108-93 (53.7%) | 98 of 148 that moved |
| 6+ pts | 35-44 (44.3%) | 40-41 (49.4%) | 52 of 69 that moved |
| 2+ pts | 400-454 (46.8%) | 451-414 (52.1%) | 411 of 644 that moved |
| 4+ pts | 129-160 (44.6%) | 148-134 (52.5%) | 150 of 217 that moved |

## Totals

Mean absolute error, 1876 games: model 13.52, DraftKings close 13.09, open 13.30
Model minus close, average: -0.48

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 354-371 (48.8%) | 388-388 (50.0%) | 319 of 648 that moved |
| 2-4 pts | 308-231 (57.1%) | 285-300 (48.7%) | 268 of 503 that moved |
| 4-6 pts | 168-179 (48.4%) | 153-137 (52.8%) | 134 of 246 that moved |
| 6+ pts | 130-133 (49.4%) | 114-106 (51.8%) | 96 of 182 that moved |
| 2+ pts | 606-543 (52.7%) | 552-543 (50.4%) | 498 of 931 that moved |
| 4+ pts | 298-312 (48.9%) | 267-243 (52.4%) | 230 of 428 that moved |

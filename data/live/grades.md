# Paper-trading grades (DraftKings)

Before Nov 5, 2026 the live ratings ignored this season's games (bug), so Nov 1-5 games were priced on preseason ratings alone. Break-even at -110 is 52.4%.

## Spread bets at the line on offer when flagged

The first time the model is N+ pts off DraftKings' then-current line, bet the model's side at that line. "Line moved our way" is closing-line value: the best early sign of a real edge, far less noisy than the record. This season lines drift ~0.35 pts toward underdogs on their own from first posting to close (none in 2020-26), so the favorite/underdog split matters.

### Forward test (games from 2026-12-12; rule fixed Dec 11)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 2 | 1-1 (50.0%) | -0.50 | 48.3% |
| Rule play involving a NY school (not bettable in NY) | 1 | 1-0 (100.0%) | +3.00 | 60.1% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 0 | - | - | - |
| Underdog, 5+ pts, a team with under 4 games | 0 | - | - | - |
| All 4+ flags | 16 | 6-10 (37.5%) | +0.88 | 53.0% |
| Underdog, 4+ pts (first candidate) | 12 | 4-8 (33.3%) | +0.92 | 53.1% |
| Favorite, 4+ pts | 4 | 2-2 (50.0%) | +0.75 | 52.6% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 0 | - | - | - |
| Rule, 2026-12 | 2 | 1-1 (50.0%) | -0.50 | 48.3% |

Stakes: 1 unit at 5-6 pts of edge, 1.5 at 6-8, 2 at 8+ (edge at the DraftKings line when flagged), at -110. Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 2u | -0.1u (-4.5%) | -0.2u (-7.8%) |
| Tracked favorites, same filters | 0 | - | - |

### Nov 6 - Dec 11 (the games the rule was found on: in-sample)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 76 | 47-29 (61.8%) | +1.82 | 56.1% |
| Rule play involving a NY school (not bettable in NY) | 8 | 6-2 (75.0%) | +1.88 | 56.3% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 33 | 15-18 (45.5%) | -0.15 | 49.5% |
| Underdog, 5+ pts, a team with under 4 games | 62 | 30-32 (48.4%) | +0.90 | 53.0% |
| All 4+ flags | 364 | 191-173 (52.5%) | +0.77 | 52.6% |
| Underdog, 4+ pts (first candidate) | 238 | 129-109 (54.2%) | +1.06 | 53.6% |
| Favorite, 4+ pts | 126 | 62-64 (49.2%) | +0.21 | 50.7% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 7 | 2-5 (28.6%) | +0.43 | 51.4% |
| Rule, 2026-11 | 53 | 29-24 (54.7%) | +1.94 | 56.5% |
| Rule, 2026-12 | 23 | 18-5 (78.3%) | +1.52 | 55.1% |

Stakes: 1 unit at 5-6 pts of edge, 1.5 at 6-8, 2 at 8+ (edge at the DraftKings line when flagged), at -110. Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 92.5u | +14.4u (+15.6%) | +7.4u (+8.0%) |
| Tracked favorites, same filters | 35u | -4.5u (-12.7%) | -1.9u (-5.5%) |

Games graded: 1830 (2026-11-01 to 2026-12-13)

## Spreads

Mean absolute error, 1830 games: model 9.66, DraftKings close 9.30, open 9.44
Model minus close, average: -0.08

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 528-462 (53.3%) | 494-487 (50.4%) | 349 of 678 that moved |
| 2-4 pts | 265-290 (47.7%) | 298-275 (52.0%) | 259 of 422 that moved |
| 4-6 pts | 92-112 (45.1%) | 105-89 (54.1%) | 93 of 143 that moved |
| 6+ pts | 35-44 (44.3%) | 38-41 (48.1%) | 51 of 67 that moved |
| 2+ pts | 392-446 (46.8%) | 441-405 (52.1%) | 403 of 632 that moved |
| 4+ pts | 127-156 (44.9%) | 143-130 (52.4%) | 144 of 210 that moved |

## Totals

Mean absolute error, 1830 games: model 13.57, DraftKings close 13.10, open 13.31
Model minus close, average: -0.48

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 347-357 (49.3%) | 379-377 (50.1%) | 309 of 633 that moved |
| 2-4 pts | 301-225 (57.2%) | 271-295 (47.9%) | 257 of 484 that moved |
| 4-6 pts | 163-178 (47.8%) | 150-136 (52.4%) | 133 of 242 that moved |
| 6+ pts | 126-131 (49.0%) | 111-106 (51.2%) | 94 of 179 that moved |
| 2+ pts | 590-534 (52.5%) | 532-537 (49.8%) | 484 of 905 that moved |
| 4+ pts | 289-309 (48.3%) | 261-242 (51.9%) | 227 of 421 that moved |

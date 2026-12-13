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
| All 4+ flags | 11 | 6-5 (54.5%) | +0.91 | 53.1% |
| Underdog, 4+ pts (first candidate) | 8 | 4-4 (50.0%) | +0.88 | 53.0% |
| Favorite, 4+ pts | 3 | 2-1 (66.7%) | +1.00 | 53.4% |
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
| All 4+ flags | 365 | 192-173 (52.6%) | +0.78 | 52.6% |
| Underdog, 4+ pts (first candidate) | 238 | 129-109 (54.2%) | +1.07 | 53.6% |
| Favorite, 4+ pts | 127 | 63-64 (49.6%) | +0.25 | 50.8% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 7 | 2-5 (28.6%) | +0.43 | 51.4% |
| Rule, 2026-11 | 53 | 29-24 (54.7%) | +1.94 | 56.5% |
| Rule, 2026-12 | 23 | 18-5 (78.3%) | +1.52 | 55.1% |

Stakes: 1 unit at 5-6 pts of edge, 1.5 at 6-8, 2 at 8+ (edge at the DraftKings line when flagged), at -110. Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 92.5u | +14.4u (+15.6%) | +7.4u (+8.0%) |
| Tracked favorites, same filters | 35u | -4.5u (-12.7%) | -1.9u (-5.5%) |

Games graded: 1802 (2026-11-01 to 2026-12-12)

## Spreads

Mean absolute error, 1802 games: model 9.63, DraftKings close 9.27, open 9.41
Model minus close, average: -0.08

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 519-450 (53.6%) | 486-481 (50.3%) | 343 of 667 that moved |
| 2-4 pts | 262-288 (47.6%) | 294-267 (52.4%) | 252 of 412 that moved |
| 4-6 pts | 92-110 (45.5%) | 104-88 (54.2%) | 91 of 141 that moved |
| 6+ pts | 35-44 (44.3%) | 38-41 (48.1%) | 51 of 67 that moved |
| 2+ pts | 389-442 (46.8%) | 436-396 (52.4%) | 394 of 620 that moved |
| 4+ pts | 127-154 (45.2%) | 142-129 (52.4%) | 142 of 208 that moved |

## Totals

Mean absolute error, 1802 games: model 13.55, DraftKings close 13.10, open 13.30
Model minus close, average: -0.50

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 339-349 (49.3%) | 373-372 (50.1%) | 305 of 626 that moved |
| 2-4 pts | 298-223 (57.2%) | 266-289 (47.9%) | 253 of 476 that moved |
| 4-6 pts | 161-176 (47.8%) | 148-133 (52.7%) | 131 of 238 that moved |
| 6+ pts | 126-128 (49.6%) | 110-106 (50.9%) | 93 of 178 that moved |
| 2+ pts | 585-527 (52.6%) | 524-528 (49.8%) | 477 of 892 that moved |
| 4+ pts | 287-304 (48.6%) | 258-239 (51.9%) | 224 of 416 that moved |

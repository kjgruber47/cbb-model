# Paper-trading grades (DraftKings)

Before Nov 5, 2026 the live ratings ignored this season's games (bug), so Nov 1-5 games were priced on preseason ratings alone. Break-even at -110 is 52.4%.

## Spread bets at the line on offer when flagged

The first time the model is N+ pts off DraftKings' then-current line, bet the model's side at that line. "Line moved our way" is closing-line value: the best early sign of a real edge, far less noisy than the record. This season lines drift ~0.35 pts toward underdogs on their own from first posting to close (none in 2020-26), so the favorite/underdog split matters.

### Forward test (games from 2026-12-12; rule fixed Dec 11)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 3 | 2-1 (66.7%) | -0.33 | 48.9% |
| Rule play involving a NY school (not bettable in NY) | 1 | 1-0 (100.0%) | +3.00 | 60.1% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 0 | - | - | - |
| Underdog, 5+ pts, a team with under 4 games | 0 | - | - | - |
| All 4+ flags | 18 | 8-10 (44.4%) | +0.83 | 52.8% |
| Underdog, 4+ pts (first candidate) | 14 | 6-8 (42.9%) | +0.86 | 52.9% |
| Favorite, 4+ pts | 4 | 2-2 (50.0%) | +0.75 | 52.6% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 0 | - | - | - |
| Rule, 2026-12 | 3 | 2-1 (66.7%) | -0.33 | 48.9% |

Stakes: 1 unit at 5-6 pts of edge, 1.5 at 6-8, 2 at 8+ (edge at the DraftKings line when flagged), at -110. Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 3u | +0.8u (+27.3%) | -0.2u (-6.7%) |
| Tracked favorites, same filters | 0 | - | - |

### Nov 6 - Dec 11 (the games the rule was found on: in-sample)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 76 | 47-29 (61.8%) | +1.80 | 56.0% |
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
| Rule plays | 92.5u | +14.4u (+15.6%) | +7.3u (+7.8%) |
| Tracked favorites, same filters | 35u | -4.5u (-12.7%) | -1.9u (-5.5%) |

Games graded: 1841 (2026-11-01 to 2026-12-14)

## Spreads

Mean absolute error, 1841 games: model 9.66, DraftKings close 9.30, open 9.44
Model minus close, average: -0.07

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 531-466 (53.3%) | 495-492 (50.2%) | 352 of 683 that moved |
| 2-4 pts | 267-291 (47.8%) | 301-276 (52.2%) | 260 of 424 that moved |
| 4-6 pts | 93-112 (45.4%) | 106-89 (54.4%) | 94 of 144 that moved |
| 6+ pts | 35-44 (44.3%) | 38-41 (48.1%) | 51 of 67 that moved |
| 2+ pts | 395-447 (46.9%) | 445-406 (52.3%) | 405 of 635 that moved |
| 4+ pts | 128-156 (45.1%) | 144-130 (52.6%) | 145 of 211 that moved |

## Totals

Mean absolute error, 1841 games: model 13.55, DraftKings close 13.09, open 13.31
Model minus close, average: -0.48

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 350-359 (49.4%) | 381-379 (50.1%) | 312 of 637 that moved |
| 2-4 pts | 302-226 (57.2%) | 274-295 (48.2%) | 259 of 487 that moved |
| 4-6 pts | 165-178 (48.1%) | 153-136 (52.9%) | 134 of 245 that moved |
| 6+ pts | 127-132 (49.0%) | 112-106 (51.4%) | 95 of 180 that moved |
| 2+ pts | 594-536 (52.6%) | 539-537 (50.1%) | 488 of 912 that moved |
| 4+ pts | 292-310 (48.5%) | 265-242 (52.3%) | 229 of 425 that moved |

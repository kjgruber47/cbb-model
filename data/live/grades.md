# Paper-trading grades (DraftKings)

Before Nov 5, 2026 the live ratings ignored this season's games (bug), so Nov 1-5 games were priced on preseason ratings alone. Break-even at -110 is 52.4%.

## Spread bets at the line on offer when flagged

The first time the model is N+ pts off DraftKings' then-current line, bet the model's side at that line. "Line moved our way" is closing-line value: the best early sign of a real edge, far less noisy than the record. This season lines drift ~0.35 pts toward underdogs on their own from first posting to close (none in 2020-26), so the favorite/underdog split matters.

### Forward test (games from 2026-12-12; rule fixed Dec 11)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 7 | 3-4 (42.9%) | +0.29 | 51.0% |
| Rule play involving a NY school (not bettable in NY) | 2 | 2-0 (100.0%) | +1.50 | 55.1% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 3 | 2-1 (66.7%) | +3.00 | 60.1% |
| Underdog, 5+ pts, a team with under 4 games | 0 | - | - | - |
| All 4+ flags | 36 | 13-23 (36.1%) | +0.83 | 52.8% |
| Underdog, 4+ pts (first candidate) | 25 | 9-16 (36.0%) | +0.88 | 53.0% |
| Favorite, 4+ pts | 11 | 4-7 (36.4%) | +0.73 | 52.5% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 1 | 0-1 (0.0%) | +1.00 | 53.4% |
| Rule, 2026-12 | 7 | 3-4 (42.9%) | +0.29 | 51.0% |

Stakes: 1 unit at 5-6 pts of edge, 1.5 at 6-8, 2 at 8+ (edge at the DraftKings line when flagged), at -110. Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 7.5u | -1.8u (-23.6%) | -0.1u (-1.9%) |
| Tracked favorites, same filters | 4u | +0.8u (+19.3%) | +0.6u (+14.0%) |

### Nov 6 - Dec 11 (the games the rule was found on: in-sample)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 75 | 46-29 (61.3%) | +1.77 | 56.0% |
| Rule play involving a NY school (not bettable in NY) | 8 | 6-2 (75.0%) | +1.88 | 56.3% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 33 | 15-18 (45.5%) | -0.15 | 49.5% |
| Underdog, 5+ pts, a team with under 4 games | 62 | 30-32 (48.4%) | +0.90 | 53.1% |
| All 4+ flags | 365 | 191-174 (52.3%) | +0.76 | 52.6% |
| Underdog, 4+ pts (first candidate) | 239 | 129-110 (54.0%) | +1.05 | 53.6% |
| Favorite, 4+ pts | 126 | 62-64 (49.2%) | +0.21 | 50.7% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 7 | 2-5 (28.6%) | +0.43 | 51.5% |
| Rule, 2026-11 | 53 | 29-24 (54.7%) | +1.94 | 56.5% |
| Rule, 2026-12 | 22 | 17-5 (77.3%) | +1.36 | 54.6% |

Stakes: 1 unit at 5-6 pts of edge, 1.5 at 6-8, 2 at 8+ (edge at the DraftKings line when flagged), at -110. Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 91.5u | +13.5u (+14.7%) | +7.2u (+7.8%) |
| Tracked favorites, same filters | 35u | -4.5u (-12.7%) | -1.9u (-5.5%) |


### Shadow model v2 vs live v1 (games from 2026-12-17; v2 logged only, never alerted)

v2 = half of each team's 3-point shooting luck removed + a back-to-back rest term; its totals come from a separate fit with faster-moving pace ratings (params_v2.json). Backtest 2020-26: extra error vs the close 0.176 -> 0.129 pts/game (spreads), 0.242 -> 0.156 (totals).

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| Rule plays, v1 (live) | 0 | - | - | - |
| Rule plays, v2 (shadow) | 0 | - | - | - |
|   v2 only (v1 didn't flag) | 0 | - | - | - |
|   v1 only (v2 didn't flag) | 0 | - | - | - |
| Totals 6+ off DraftKings, v1 | 0 | - | - | - |
| Totals 6+ off DraftKings, v2 | 0 | - | - | - |

Every finished game since v2 started, each model's last pregame number (same games). Lower is better; positive difference = v2 better; t of 2+ is a clear difference.

| Average distance | Games | v1 | v2 | v1 minus v2 |
| --- | --- | --- | --- | --- |
| Spread: model to DraftKings close | 0 | - | - | - |
| Spread: model to final margin | 0 | - | - | - |
| Total: model to DraftKings close | 0 | - | - | - |
| Total: model to final total | 0 | - | - | - |
Games graded: 1920 (2026-11-01 to 2026-12-16)

## Spreads

Mean absolute error, 1920 games: model 9.60, DraftKings close 9.22, open 9.37
Model minus close, average: -0.06

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 547-496 (52.4%) | 523-514 (50.4%) | 374 of 722 that moved |
| 2-4 pts | 276-305 (47.5%) | 307-289 (51.5%) | 266 of 438 that moved |
| 4-6 pts | 96-119 (44.7%) | 108-94 (53.5%) | 98 of 149 that moved |
| 6+ pts | 35-44 (44.3%) | 40-42 (48.8%) | 53 of 70 that moved |
| 2+ pts | 407-468 (46.5%) | 455-425 (51.7%) | 417 of 657 that moved |
| 4+ pts | 131-163 (44.6%) | 148-136 (52.1%) | 151 of 219 that moved |

## Totals

Mean absolute error, 1920 games: model 13.56, DraftKings close 13.11, open 13.33
Model minus close, average: -0.48

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 365-380 (49.0%) | 404-395 (50.6%) | 330 of 666 that moved |
| 2-4 pts | 313-237 (56.9%) | 291-306 (48.7%) | 275 of 512 that moved |
| 4-6 pts | 173-180 (49.0%) | 156-141 (52.5%) | 136 of 253 that moved |
| 6+ pts | 130-140 (48.1%) | 114-108 (51.4%) | 97 of 184 that moved |
| 2+ pts | 616-557 (52.5%) | 561-555 (50.3%) | 508 of 949 that moved |
| 4+ pts | 303-320 (48.6%) | 270-249 (52.0%) | 233 of 437 that moved |

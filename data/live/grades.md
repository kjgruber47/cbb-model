# Paper-trading grades (DraftKings)

Before Nov 5, 2026 the live ratings ignored this season's games (bug), so Nov 1-5 games were priced on preseason ratings alone. Break-even at -110 is 52.4%.

## Spread bets at the line on offer when flagged

The first time the model is 4+ pts off DraftKings' then-current line, bet the model's side at that line. "Line moved our way" is closing-line value: the best early sign of a real edge, far less noisy than the record. Lines drift toward underdogs on their own (about 0.7 pts from first posting to close this season), so the favorite/underdog split matters.

### Forward test of the candidate rule (games from 2026-12-12, rule fixed Dec 11)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| All 4+ flags | 0 | - | - | - |
| On the underdog (candidate rule) | 0 | - | - | - |
| On the favorite | 0 | - | - | - |

### Since the Nov 5 fix (includes the games the rule was found on)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| All 4+ flags | 396 | 214-182 (54.0%) | +0.89 | 52.8% |
| On the underdog (candidate rule) | 272 | 155-117 (57.0%) | +1.49 | 54.5% |
| On the favorite | 124 | 59-65 (47.6%) | -0.42 | 49.0% |
| Underdog, 2026-11 | 222 | 124-98 (55.9%) | +1.58 | 54.7% |
| Underdog, 2026-12 | 50 | 31-19 (62.0%) | +1.12 | 53.8% |

Games graded: 1716 (2026-11-01 to 2026-12-10)

## Spreads

Mean absolute error, 1716 games: model 9.81, DraftKings close 9.33, open 9.57
Model minus close, average: -0.08

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 474-419 (53.1%) | 452-442 (50.6%) | 337 of 643 that moved |
| 2-4 pts | 242-271 (47.2%) | 274-257 (51.6%) | 240 of 395 that moved |
| 4-6 pts | 93-105 (47.0%) | 109-85 (56.2%) | 97 of 146 that moved |
| 6+ pts | 53-56 (48.6%) | 47-49 (49.0%) | 59 of 82 that moved |
| 2+ pts | 388-432 (47.3%) | 430-391 (52.4%) | 396 of 623 that moved |
| 4+ pts | 146-161 (47.6%) | 156-134 (53.8%) | 156 of 228 that moved |

## Totals

Mean absolute error, 1716 games: model 13.53, DraftKings close 13.05, open 13.27
Model minus close, average: -0.63

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 313-330 (48.7%) | 341-337 (50.3%) | 274 of 568 that moved |
| 2-4 pts | 271-214 (55.9%) | 235-280 (45.6%) | 237 of 448 that moved |
| 4-6 pts | 159-167 (48.8%) | 146-130 (52.9%) | 131 of 237 that moved |
| 6+ pts | 134-126 (51.5%) | 124-120 (50.8%) | 110 of 205 that moved |
| 2+ pts | 564-507 (52.7%) | 505-530 (48.8%) | 478 of 890 that moved |
| 4+ pts | 293-293 (50.0%) | 270-250 (51.9%) | 241 of 442 that moved |

# Paper-trading grades (DraftKings)

Before Nov 5, 2026 the live ratings ignored this season's games (bug), so Nov 1-5 games were priced on preseason ratings alone. Break-even at -110 is 52.4%.

## Spread bets at the line on offer when flagged

The first time the model is N+ pts off DraftKings' then-current line, bet the model's side at that line. "Line moved our way" is closing-line value: the best early sign of a real edge, far less noisy than the record. This season lines drift ~0.35 pts toward underdogs on their own from first posting to close (none in 2020-26), so the favorite/underdog split matters.

### Forward test (games from 2026-12-12; rule fixed Dec 11)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 14 | 6-8 (42.9%) | +0.21 | 50.7% |
|   of which: DraftKings jumped 2+ pts against our side in one step (6 h before the flag) | 4 | 3-1 (75.0%) | +0.75 | 52.5% |
|   of which: biggest step against was 1 pt (ordinary movement) | 6 | 2-4 (33.3%) | -0.50 | 48.3% |
|   of which: no step against | 4 | 1-3 (25.0%) | +0.75 | 52.5% |
|   of which: our side's star missed its last game | 4 | 2-2 (50.0%) | +0.25 | 50.8% |
| Rule play involving a NY school (not bettable in NY) | 3 | 3-0 (100.0%) | +1.00 | 53.4% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 8 | 4-4 (50.0%) | +1.00 | 53.3% |
| Underdog, 5+ pts, a team with under 4 games | 0 | - | - | - |
| All 4+ flags | 81 | 33-48 (40.7%) | +0.75 | 52.5% |
| Underdog, 4+ pts (first candidate) | 55 | 25-30 (45.5%) | +0.89 | 53.0% |
| Favorite, 4+ pts | 26 | 8-18 (30.8%) | +0.46 | 51.6% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 4 | 0-4 (0.0%) | +0.75 | 52.5% |
| Rule, 2026-12 | 14 | 6-8 (42.9%) | +0.21 | 50.7% |

Stakes: a flat 1 unit on every play, at the DraftKings line when flagged, at -110. (Until Dec 22 this table used 1.5 units at 6-8 pts of edge and 2 at 8+.) Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 14u | -2.5u (-18.2%) | -0.4u (-3.2%) |
| Tracked favorites, same filters | 8u | -0.4u (-4.6%) | +0.1u (+1.8%) |

### Nov 6 - Dec 11 (the games the rule was found on: in-sample)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 75 | 46-29 (61.3%) | +1.75 | 55.8% |
|   of which: DraftKings jumped 2+ pts against our side in one step (6 h before the flag) | 10 | 5-5 (50.0%) | +1.60 | 55.4% |
|   of which: biggest step against was 1 pt (ordinary movement) | 22 | 16-6 (72.7%) | +0.86 | 52.9% |
|   of which: no step against | 43 | 25-18 (58.1%) | +2.23 | 57.4% |
|   of which: our side's star missed its last game | 2 | 1-1 (50.0%) | +1.50 | 55.0% |
| Rule play involving a NY school (not bettable in NY) | 8 | 6-2 (75.0%) | +1.88 | 56.3% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 34 | 15-19 (44.1%) | -0.15 | 49.5% |
| Underdog, 5+ pts, a team with under 4 games | 62 | 30-32 (48.4%) | +0.90 | 53.0% |
| All 4+ flags | 364 | 190-174 (52.2%) | +0.77 | 52.6% |
| Underdog, 4+ pts (first candidate) | 238 | 128-110 (53.8%) | +1.07 | 53.6% |
| Favorite, 4+ pts | 126 | 62-64 (49.2%) | +0.21 | 50.7% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 7 | 2-5 (28.6%) | +0.43 | 51.4% |
| Rule, 2026-11 | 53 | 29-24 (54.7%) | +1.91 | 56.3% |
| Rule, 2026-12 | 22 | 17-5 (77.3%) | +1.36 | 54.6% |

Stakes: a flat 1 unit on every play, at the DraftKings line when flagged, at -110. (Until Dec 22 this table used 1.5 units at 6-8 pts of edge and 2 at 8+.) Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 75u | +12.8u (+17.1%) | +4.9u (+6.6%) |
| Tracked favorites, same filters | 34u | -5.4u (-15.8%) | -1.9u (-5.5%) |


### Shadow model v2 vs live v1 (games from 2026-12-17; v2 logged only, never alerted)

v2 = half of each team's 3-point shooting luck removed + a back-to-back rest term; its totals come from a separate fit with faster-moving pace ratings (params_v2.json). Backtest 2020-26: extra error vs the close 0.176 -> 0.129 pts/game (spreads), 0.242 -> 0.156 (totals).

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| Rule plays, v1 (live) | 7 | 3-4 (42.9%) | +0.14 | 50.5% |
| Rule plays, v2 (shadow) | 8 | 3-5 (37.5%) | +1.00 | 53.3% |
|   v2 only (v1 didn't flag) | 4 | 2-2 (50.0%) | +2.00 | 56.7% |
|   v1 only (v2 didn't flag) | 3 | 2-1 (66.7%) | +1.33 | 54.5% |
| Totals 6+ off DraftKings, v1 | 44 | 23-21 (52.3%) | +1.00 | 52.4% |
| Totals 6+ off DraftKings, v2 | 22 | 8-14 (36.4%) | +0.68 | 51.6% |

Every finished game since v2 started, each model's last pregame number (same games). Lower is better; positive difference = v2 better; t of 2+ is a clear difference.

| Average distance | Games | v1 | v2 | v1 minus v2 |
| --- | --- | --- | --- | --- |
| Spread: model to DraftKings close | 284 | 1.89 | 1.62 | +0.27 (t 4.7) |
| Spread: model to final margin | 284 | 10.31 | 10.31 | -0.00 (t -0.1) |
| Total: model to DraftKings close | 284 | 2.56 | 2.05 | +0.51 (t 6.6) |
| Total: model to final total | 284 | 13.76 | 13.75 | +0.02 (t 0.2) |

### Watch: fade the team whose star missed its last game (not played)

Star = top player by minutes, 28+ mpg, 18%+ of team points; bet against his team at DraftKings' opener / close. 2014-26: 27%+ stars 64.5% vs the open, 58.8% vs the close (all stars 54.7% / 52.5%). Tracked from 2026-12-23; earlier games are a look back.

| Games | Fades | vs DK open | vs DK close | Close moved toward the fade |
| --- | --- | --- | --- | --- |
| From 2026-12-23, star 27%+ of points | 0 | - | - | - |
| From 2026-12-23, all stars | 0 | - | - | - |
| Look back (before 2026-12-23), star 27%+ | 4 | 2-2 (50.0%) | 2-2 (50.0%) | +0.50 |
| Look back (before 2026-12-23), all stars | 87 | 42-45 (48.3%) | 46-41 (52.9%) | +0.48 |


### Play score: which plays are best (games from 2026-12-24; information only)

Top group = underdogs 4-5 pts off that score 0.9+ (v1 and v2 agree, found early, nobody important missing). On seasons the score hadn't seen: top group 68-46 (+1.04 line value), other 4-5s 163-166 (+0.35). About 0.7 is needed to beat -110.

No finished games yet.


### 30-day tempo totals (games from 2026-12-19; logged only, never alerted)

v2's totals with faster-fading tempo: a game's weight halves every 30 days, last season counts as 2.5 games (params_t30.json). Backtest 2020-26: extra totals error vs the close 0.156 -> 0.130 pts/game; no gain in November, most from January on. Spreads are not affected.

Same 238 finished games for all three, last pregame number. Lower is better.

| Totals | Distance to DraftKings close | Extra error vs the close | 6+ off DraftKings | Line moved our way (pts) |
| --- | --- | --- | --- | --- |
| v1 | 2.59 | +0.34 | 20-21 (48.8%) | +1.17 |
| v2 | 2.05 | +0.42 | 6-14 (30.0%) | +0.85 |
| 30-day tempo | 2.11 | +0.38 | 9-11 (45.0%) | +0.95 |

30-day tempo better than v2 by +0.042 pts/game (t 0.7; 2+ is a clear difference).

Games graded: 2204 (2026-11-01 to 2026-12-22)

## Spreads

Mean absolute error, 2204 games: model 9.69, DraftKings close 9.32, open 9.46
Model minus close, average: -0.04

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 616-597 (50.8%) | 608-605 (50.1%) | 444 of 849 that moved |
| 2-4 pts | 320-351 (47.7%) | 345-331 (51.0%) | 294 of 484 that moved |
| 4-6 pts | 105-131 (44.5%) | 121-107 (53.1%) | 113 of 168 that moved |
| 6+ pts | 35-47 (42.7%) | 40-42 (48.8%) | 53 of 70 that moved |
| 2+ pts | 460-529 (46.5%) | 506-480 (51.3%) | 460 of 722 that moved |
| 4+ pts | 140-178 (44.0%) | 161-149 (51.9%) | 166 of 238 that moved |

## Totals

Mean absolute error, 2204 games: model 13.58, DraftKings close 13.15, open 13.38
Model minus close, average: -0.42

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 427-448 (48.8%) | 457-454 (50.2%) | 385 of 755 that moved |
| 2-4 pts | 362-283 (56.1%) | 350-360 (49.3%) | 332 of 598 that moved |
| 4-6 pts | 187-202 (48.1%) | 173-160 (52.0%) | 156 of 287 that moved |
| 6+ pts | 142-151 (48.5%) | 127-118 (51.8%) | 113 of 206 that moved |
| 2+ pts | 691-636 (52.1%) | 650-638 (50.5%) | 601 of 1091 that moved |
| 4+ pts | 329-353 (48.2%) | 300-278 (51.9%) | 269 of 493 that moved |

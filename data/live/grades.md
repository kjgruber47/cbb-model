# Paper-trading grades (DraftKings)

Before Nov 5, 2026 the live ratings ignored this season's games (bug), so Nov 1-5 games were priced on preseason ratings alone. Break-even at -110 is 52.4%.

## Spread bets at the line on offer when flagged

The first time the model is N+ pts off DraftKings' then-current line, bet the model's side at that line. "Line moved our way" is closing-line value: the best early sign of a real edge, far less noisy than the record. This season lines drift ~0.35 pts toward underdogs on their own from first posting to close (none in 2020-26), so the favorite/underdog split matters.

### Forward test (games from 2026-12-12; rule fixed Dec 11)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 15 | 7-8 (46.7%) | +0.27 | 50.9% |
|   of which: DraftKings jumped 2+ pts against our side in one step (6 h before the flag) | 4 | 3-1 (75.0%) | +0.75 | 52.5% |
|   of which: biggest step against was 1 pt (ordinary movement) | 6 | 2-4 (33.3%) | -0.50 | 48.3% |
|   of which: no step against | 5 | 2-3 (40.0%) | +0.80 | 52.7% |
|   of which: our side's star missed its last game | 5 | 3-2 (60.0%) | +0.40 | 51.4% |
| Rule play involving a NY school (not bettable in NY) | 3 | 3-0 (100.0%) | +1.00 | 53.4% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 8 | 4-4 (50.0%) | +1.00 | 53.3% |
| Underdog, 5+ pts, a team with under 4 games | 0 | - | - | - |
| All 4+ flags | 83 | 35-48 (42.2%) | +0.80 | 52.7% |
| Underdog, 4+ pts (first candidate) | 56 | 26-30 (46.4%) | +0.89 | 53.0% |
| Favorite, 4+ pts | 27 | 9-18 (33.3%) | +0.59 | 52.0% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 4 | 0-4 (0.0%) | +0.75 | 52.5% |
| Rule, 2026-12 | 15 | 7-8 (46.7%) | +0.27 | 50.9% |

Stakes: a flat 1 unit on every play, at the DraftKings line when flagged, at -110. (Until Dec 22 this table used 1.5 units at 6-8 pts of edge and 2 at 8+.) Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 15u | -1.6u (-10.9%) | -0.4u (-2.8%) |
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
| Rule plays, v1 (live) | 8 | 4-4 (50.0%) | +0.25 | 50.8% |
| Rule plays, v2 (shadow) | 9 | 4-5 (44.4%) | +1.00 | 53.4% |
|   v2 only (v1 didn't flag) | 4 | 2-2 (50.0%) | +2.00 | 56.7% |
|   v1 only (v2 didn't flag) | 3 | 2-1 (66.7%) | +1.33 | 54.5% |
| Totals 6+ off DraftKings, v1 | 45 | 24-21 (53.3%) | +0.93 | 52.2% |
| Totals 6+ off DraftKings, v2 | 23 | 9-14 (39.1%) | +0.61 | 51.4% |

Every finished game since v2 started, each model's last pregame number (same games). Lower is better; positive difference = v2 better; t of 2+ is a clear difference.

| Average distance | Games | v1 | v2 | v1 minus v2 |
| --- | --- | --- | --- | --- |
| Spread: model to DraftKings close | 293 | 1.91 | 1.64 | +0.27 (t 4.8) |
| Spread: model to final margin | 293 | 10.22 | 10.22 | -0.00 (t -0.0) |
| Total: model to DraftKings close | 293 | 2.56 | 2.06 | +0.51 (t 6.7) |
| Total: model to final total | 293 | 13.79 | 13.73 | +0.05 (t 0.6) |

### Watch: fade the team whose star missed its last game (not played)

Star = top player by minutes, 28+ mpg, 18%+ of team points; bet against his team at DraftKings' opener / close. 2014-26: 27%+ stars 64.5% vs the open, 58.8% vs the close (all stars 54.7% / 52.5%). Tracked from 2026-12-23; earlier games are a look back.

| Games | Fades | vs DK open | vs DK close | Close moved toward the fade |
| --- | --- | --- | --- | --- |
| From 2026-12-23, star 27%+ of points | 0 | - | - | - |
| From 2026-12-23, all stars | 2 | 0-2 (0.0%) | 0-2 (0.0%) | -0.50 |
| Look back (before 2026-12-23), star 27%+ | 4 | 2-2 (50.0%) | 2-2 (50.0%) | +0.50 |
| Look back (before 2026-12-23), all stars | 87 | 42-45 (48.3%) | 46-41 (52.9%) | +0.48 |


### Play score: which plays are best (games from 2026-12-24; information only)

Top group = underdogs 4-5 pts off that score 0.9+ (v1 and v2 agree, found early, nobody important missing). On seasons the score hadn't seen: top group 68-46 (+1.04 line value), other 4-5s 163-166 (+0.35). About 0.7 is needed to beat -110.

No finished games yet.


### 30-day tempo totals (games from 2026-12-19; logged only, never alerted)

v2's totals with faster-fading tempo: a game's weight halves every 30 days, last season counts as 2.5 games (params_t30.json). Backtest 2020-26: extra totals error vs the close 0.156 -> 0.130 pts/game; no gain in November, most from January on. Spreads are not affected.

Same 247 finished games for all three, last pregame number. Lower is better.

| Totals | Distance to DraftKings close | Extra error vs the close | 6+ off DraftKings | Line moved our way (pts) |
| --- | --- | --- | --- | --- |
| v1 | 2.60 | +0.37 | 21-21 (50.0%) | +1.10 |
| v2 | 2.06 | +0.40 | 7-14 (33.3%) | +0.76 |
| 30-day tempo | 2.11 | +0.36 | 10-11 (47.6%) | +0.81 |

30-day tempo better than v2 by +0.036 pts/game (t 0.6; 2+ is a clear difference).

Games graded: 2213 (2026-11-01 to 2026-12-23)

## Spreads

Mean absolute error, 2213 games: model 9.68, DraftKings close 9.31, open 9.45
Model minus close, average: -0.03

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 616-600 (50.7%) | 608-607 (50.0%) | 445 of 850 that moved |
| 2-4 pts | 323-353 (47.8%) | 348-333 (51.1%) | 295 of 487 that moved |
| 4-6 pts | 106-131 (44.7%) | 122-107 (53.3%) | 114 of 169 that moved |
| 6+ pts | 35-47 (42.7%) | 41-42 (49.4%) | 54 of 71 that moved |
| 2+ pts | 464-531 (46.6%) | 511-482 (51.5%) | 463 of 727 that moved |
| 4+ pts | 141-178 (44.2%) | 163-149 (52.2%) | 168 of 240 that moved |

## Totals

Mean absolute error, 2213 games: model 13.59, DraftKings close 13.15, open 13.38
Model minus close, average: -0.42

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 429-452 (48.7%) | 459-460 (49.9%) | 388 of 762 that moved |
| 2-4 pts | 362-285 (56.0%) | 350-361 (49.2%) | 333 of 599 that moved |
| 4-6 pts | 187-202 (48.1%) | 173-160 (52.0%) | 156 of 287 that moved |
| 6+ pts | 143-151 (48.6%) | 127-118 (51.8%) | 113 of 206 that moved |
| 2+ pts | 692-638 (52.0%) | 650-639 (50.4%) | 602 of 1092 that moved |
| 4+ pts | 330-353 (48.3%) | 300-278 (51.9%) | 269 of 493 that moved |

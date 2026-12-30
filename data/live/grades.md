# Paper-trading grades (DraftKings)

Before Nov 5, 2026 the live ratings ignored this season's games (bug), so Nov 1-5 games were priced on preseason ratings alone. Break-even at -110 is 52.4%.

## Spread bets at the line on offer when flagged

The first time the model is N+ pts off DraftKings' then-current line, bet the model's side at that line. "Line moved our way" is closing-line value: the best early sign of a real edge, far less noisy than the record. This season lines drift ~0.35 pts toward underdogs on their own from first posting to close (none in 2020-26), so the favorite/underdog split matters.

### Forward test (games from 2026-12-12; rule fixed Dec 11)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 18 | 8-10 (44.4%) | +0.50 | 51.7% |
|   of which: DraftKings jumped 2+ pts against our side in one step (6 h before the flag) | 4 | 3-1 (75.0%) | +0.75 | 52.5% |
|   of which: biggest step against was 1 pt (ordinary movement) | 6 | 2-4 (33.3%) | -0.50 | 48.3% |
|   of which: no step against | 8 | 3-5 (37.5%) | +1.12 | 53.8% |
|   of which: our side's star missed its last game | 5 | 3-2 (60.0%) | +0.40 | 51.4% |
| Rule play involving a NY school (not bettable in NY) | 4 | 4-0 (100.0%) | +1.25 | 54.2% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 9 | 4-5 (44.4%) | +0.89 | 53.0% |
| Underdog, 5+ pts, a team with under 4 games | 0 | - | - | - |
| All 4+ flags | 93 | 41-52 (44.1%) | +0.84 | 52.8% |
| Underdog, 4+ pts (first candidate) | 64 | 31-33 (48.4%) | +0.97 | 53.3% |
| Favorite, 4+ pts | 29 | 10-19 (34.5%) | +0.55 | 51.8% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 5 | 1-4 (20.0%) | +0.60 | 52.0% |
| Rule, 2026-12 | 18 | 8-10 (44.4%) | +0.50 | 51.7% |

Stakes: a flat 1 unit on every play, at the DraftKings line when flagged, at -110. (Until Dec 22 this table used 1.5 units at 6-8 pts of edge and 2 at 8+.) Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 18u | -2.7u (-15.2%) | -0.2u (-1.3%) |
| Tracked favorites, same filters | 9u | -1.4u (-15.2%) | +0.1u (+1.1%) |

### Nov 6 - Dec 11 (the games the rule was found on: in-sample)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 75 | 46-29 (61.3%) | +1.75 | 55.8% |
|   of which: DraftKings jumped 2+ pts against our side in one step (6 h before the flag) | 10 | 5-5 (50.0%) | +1.60 | 55.4% |
|   of which: biggest step against was 1 pt (ordinary movement) | 22 | 16-6 (72.7%) | +0.86 | 52.9% |
|   of which: no step against | 43 | 25-18 (58.1%) | +2.23 | 57.4% |
|   of which: our side's star missed its last game | 3 | 1-2 (33.3%) | +3.67 | 61.7% |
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
| Rule plays | 75u | +12.8u (+17.1%) | +4.9u (+6.5%) |
| Tracked favorites, same filters | 34u | -5.4u (-15.8%) | -1.9u (-5.5%) |


### Shadow model v2 vs live v1 (games from 2026-12-17; v2 logged only, never alerted)

v2 = half of each team's 3-point shooting luck removed + a back-to-back rest term; its totals come from a separate fit with faster-moving pace ratings (params_v2.json). Backtest 2020-26: extra error vs the close 0.176 -> 0.129 pts/game (spreads), 0.242 -> 0.156 (totals).

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| Rule plays, v1 (live) | 11 | 5-6 (45.5%) | +0.64 | 52.1% |
| Rule plays, v2 (shadow) | 11 | 4-7 (36.4%) | +1.27 | 54.3% |
|   v2 only (v1 didn't flag) | 4 | 2-2 (50.0%) | +2.00 | 56.7% |
|   v1 only (v2 didn't flag) | 4 | 3-1 (75.0%) | +1.00 | 53.4% |
| Totals 6+ off DraftKings, v1 | 58 | 28-30 (48.3%) | +0.78 | 51.8% |
| Totals 6+ off DraftKings, v2 | 27 | 10-17 (37.0%) | +0.48 | 51.1% |

Every finished game since v2 started, each model's last pregame number (same games). Lower is better; positive difference = v2 better; t of 2+ is a clear difference.

| Average distance | Games | v1 | v2 | v1 minus v2 |
| --- | --- | --- | --- | --- |
| Spread: model to DraftKings close | 359 | 1.89 | 1.64 | +0.25 (t 4.8) |
| Spread: model to final margin | 359 | 10.23 | 10.22 | +0.01 (t 0.2) |
| Total: model to DraftKings close | 359 | 2.64 | 2.14 | +0.50 (t 7.3) |
| Total: model to final total | 359 | 13.74 | 13.64 | +0.10 (t 1.2) |

### Watch: fade the team whose star missed its last game (not played)

Star = top player by minutes, 28+ mpg, 18%+ of team points; bet against his team at DraftKings' opener / close. 2014-26: 27%+ stars 64.5% vs the open, 58.8% vs the close (all stars 54.7% / 52.5%). Tracked from 2026-12-23; earlier games are a look back.

| Games | Fades | vs DK open | vs DK close | Close moved toward the fade |
| --- | --- | --- | --- | --- |
| From 2026-12-23, star 27%+ of points | 0 | - | - | - |
| From 2026-12-23, all stars | 11 | 3-8 (27.3%) | 3-8 (27.3%) | +0.36 |
| Look back (before 2026-12-23), star 27%+ | 4 | 2-2 (50.0%) | 2-2 (50.0%) | +0.50 |
| Look back (before 2026-12-23), all stars | 87 | 42-45 (48.3%) | 46-41 (52.9%) | +0.48 |


### Play score: which plays are best (games from 2026-12-24; information only)

Top group = underdogs 4-5 pts off that score 0.9+ (v1 and v2 agree, found early, nobody important missing). On seasons the score hadn't seen: top group 68-46 (+1.04 line value), other 4-5s 163-166 (+0.35). About 0.7 is needed to beat -110.

| Underdogs | n | Record | Line moved our way (pts) |
| --- | --- | --- | --- |
| **Top group, 4-5 pts off** | 5 | 4-1 (80.0%) | +1.40 |
| Other 4-5 pts off | 0 | - | - |
| Rule plays scoring 1.2+ | 2 | 0-2 (0.0%) | +3.00 |
| Rule plays scoring 0.6-1.2 | 1 | 1-0 (100.0%) | +0.00 |
| Rule plays scoring under 0.6 | 0 | - | - |


### Watch: bet against teams on lucky shooting (games from 2026-12-29; not played)

Luck = points a game from threes and free throws above the shooters' usual rates, minus the same for opponents. When two teams are 4+ points apart, take the unlucky one if at least one sign agrees: **v2** is 3+ points off the line on that side, the lucky team is **missing players** (0.5+ points more), or its **own threes** are very hot (6+ points a game). Against the closing line in 2013-26: 2499-1992 (55.6%) with a sign, 51.5% without. This season before tracking (Nov 12 - Dec 28, DraftKings' morning line): 136-109 with a sign, 230-215 without. Break-even is 52.4%. Decide after about 150-200 graded picks.

| Games | n | DraftKings line | Best NY line | Return at best NY line | Line moved our way (pts) |
| --- | --- | --- | --- | --- | --- |
| **With a sign (the pick)** | 9 | 3-6 (33.3%) | 3-6 (33.3%) | -35.8% | +0.11 |
| v2 agrees | 2 | 0-2 (0.0%) | 0-2 (0.0%) | -100.0% | +1.00 |
| Lucky team missing players | 6 | 3-3 (50.0%) | 3-3 (50.0%) | -3.7% | +0.00 |
| Lucky team's own threes very hot | 2 | 1-1 (50.0%) | 1-1 (50.0%) | -4.1% | -0.50 |
| No sign (for comparison) | 9 | 5-4 (55.6%) | 5-4 (55.6%) | +5.8% | +0.00 |

**Being tracked today** (not plays)

| Tip (ET) | Unlucky team | DraftKings | Best NY line | Luck gap | Why |
| --- | --- | --- | --- | --- | --- |
| 2:00 PM | New Haven (away) vs Nebraska | +38.5 | BetMGM +38.5 (-110) | 9.8 | opponent's own threes are very hot (6.9 pts a game) |
| 7:00 PM | Northern Kentucky (home) vs IU Indianapolis | -2.5 | Bally Bet -1.5 (-125) | 5.2 | opponent is missing more (0.7 pts) |


### 30-day tempo totals (games from 2026-12-19; logged only, never alerted)

v2's totals with faster-fading tempo: a game's weight halves every 30 days, last season counts as 2.5 games (params_t30.json). Backtest 2020-26: extra totals error vs the close 0.156 -> 0.130 pts/game; no gain in November, most from January on. Spreads are not affected.

Same 313 finished games for all three, last pregame number. Lower is better.

| Totals | Distance to DraftKings close | Extra error vs the close | 6+ off DraftKings | Line moved our way (pts) |
| --- | --- | --- | --- | --- |
| v1 | 2.68 | +0.51 | 25-30 (45.5%) | +0.89 |
| v2 | 2.16 | +0.47 | 8-17 (32.0%) | +0.60 |
| 30-day tempo | 2.20 | +0.46 | 12-16 (42.9%) | +0.79 |

30-day tempo better than v2 by +0.006 pts/game (t 0.1; 2+ is a clear difference).

Games graded: 2279 (2026-11-01 to 2026-12-29)

## Spreads

Mean absolute error, 2279 games: model 9.70, DraftKings close 9.34, open 9.47
Model minus close, average: -0.04

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 637-621 (50.6%) | 630-630 (50.0%) | 465 of 881 that moved |
| 2-4 pts | 328-366 (47.3%) | 356-341 (51.1%) | 304 of 500 that moved |
| 4-6 pts | 110-133 (45.3%) | 124-110 (53.0%) | 118 of 174 that moved |
| 6+ pts | 35-47 (42.7%) | 41-42 (49.4%) | 54 of 71 that moved |
| 2+ pts | 473-546 (46.4%) | 521-493 (51.4%) | 476 of 745 that moved |
| 4+ pts | 145-180 (44.6%) | 165-152 (52.1%) | 172 of 245 that moved |

## Totals

Mean absolute error, 2279 games: model 13.58, DraftKings close 13.14, open 13.37
Model minus close, average: -0.42

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 444-464 (48.9%) | 480-471 (50.5%) | 409 of 790 that moved |
| 2-4 pts | 371-295 (55.7%) | 360-370 (49.3%) | 340 of 615 that moved |
| 4-6 pts | 190-209 (47.6%) | 176-167 (51.3%) | 160 of 297 that moved |
| 6+ pts | 147-157 (48.4%) | 128-122 (51.2%) | 117 of 210 that moved |
| 2+ pts | 708-661 (51.7%) | 664-659 (50.2%) | 617 of 1122 that moved |
| 4+ pts | 337-366 (47.9%) | 304-289 (51.3%) | 277 of 507 that moved |

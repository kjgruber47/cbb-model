# Paper-trading grades (DraftKings)

Before Nov 5, 2026 the live ratings ignored this season's games (bug), so Nov 1-5 games were priced on preseason ratings alone. Break-even at -110 is 52.4%.

## Spread bets at the line on offer when flagged

The first time the model is N+ pts off DraftKings' then-current line, bet the model's side at that line. "Line moved our way" is closing-line value: the best early sign of a real edge, far less noisy than the record. This season lines drift ~0.35 pts toward underdogs on their own from first posting to close (none in 2020-26), so the favorite/underdog split matters. DraftKings posts nothing between -1.5 and +1.5, and few games end there, so a flip between the two counts as 1.5 points, not 3 (since Jan 2).

### Forward test (games from 2026-12-12; rule fixed Dec 11)

Yardstick: the same rule over five past seasons (2021-22 to 2025-26), at the best NY line but seen only three times a day, went 112-106 (51.4%), line value +0.55, return -1.7%. It takes about +0.67 to pay the vig. Seeing lines within minutes was worth about 0.2 more this season.

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 20 | 8-12 (40.0%) | +0.57 | 51.9% |
|   of which: DraftKings jumped 2+ pts against our side in one step (6 h before the flag) | 3 | 2-1 (66.7%) | +1.00 | 53.4% |
|   of which: biggest step against was 1-1.5 pts (ordinary movement) | 8 | 3-5 (37.5%) | -0.25 | 49.2% |
|   of which: no step against | 9 | 3-6 (33.3%) | +1.17 | 54.0% |
|   of which: our side's star missed its last game | 6 | 3-3 (50.0%) | +0.50 | 51.7% |
| Rule play involving a NY school (not bettable in NY) | 5 | 4-1 (80.0%) | +0.90 | 53.1% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 10 | 4-6 (40.0%) | +0.80 | 52.7% |
| Underdog, 5+ pts, a team with under 4 games | 0 | - | - | - |
| All 4+ flags | 101 | 43-58 (42.6%) | +0.74 | 52.5% |
| Underdog, 4+ pts (first candidate) | 71 | 33-38 (46.5%) | +0.84 | 52.8% |
| Favorite, 4+ pts | 30 | 10-20 (33.3%) | +0.50 | 51.7% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 5 | 1-4 (20.0%) | +0.60 | 52.0% |
| Rule, 2026-12 | 20 | 8-12 (40.0%) | +0.57 | 51.9% |

Stakes: a flat 1 unit on every play, at the DraftKings line when flagged, at -110. (Until Dec 22 this table used 1.5 units at 6-8 pts of edge and 2 at 8+.) Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 20u | -4.7u (-23.6%) | -0.2u (-0.8%) |
| Tracked favorites, same filters | 10u | -2.4u (-23.6%) | +0.1u (+0.6%) |

### Nov 6 - Dec 11 (the games the rule was found on: in-sample)

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| **Rule: underdog, 5+ pts, both teams 4+ games, no NY schools** | 75 | 46-29 (61.3%) | +1.59 | 55.3% |
|   of which: DraftKings jumped 2+ pts against our side in one step (6 h before the flag) | 5 | 2-3 (40.0%) | +1.20 | 54.1% |
|   of which: biggest step against was 1-1.5 pts (ordinary movement) | 27 | 19-8 (70.4%) | +0.91 | 53.1% |
|   of which: no step against | 43 | 25-18 (58.1%) | +2.06 | 56.9% |
|   of which: our side's star missed its last game | 2 | 1-1 (50.0%) | +4.00 | 62.7% |
| Rule play involving a NY school (not bettable in NY) | 8 | 6-2 (75.0%) | +1.88 | 56.3% |
| Favorite, 5+ pts, both teams 4+ games (tracked) | 34 | 15-19 (44.1%) | -0.10 | 49.7% |
| Underdog, 5+ pts, a team with under 4 games | 62 | 30-32 (48.4%) | +0.83 | 52.8% |
| All 4+ flags | 364 | 190-174 (52.2%) | +0.71 | 52.4% |
| Underdog, 4+ pts (first candidate) | 238 | 128-110 (53.8%) | +0.96 | 53.2% |
| Favorite, 4+ pts | 126 | 62-64 (49.2%) | +0.24 | 50.8% |
| Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played) | 7 | 2-5 (28.6%) | +0.21 | 50.7% |
| Rule, 2026-11 | 53 | 29-24 (54.7%) | +1.74 | 55.8% |
| Rule, 2026-12 | 22 | 17-5 (77.3%) | +1.23 | 54.1% |

Stakes: a flat 1 unit on every play, at the DraftKings line when flagged, at -110. (Until Dec 22 this table used 1.5 units at 6-8 pts of edge and 2 at 8+.) Expected = what the closing line implies.

| Units | Risked | Won | Expected if close is right |
| --- | --- | --- | --- |
| Rule plays | 75u | +12.8u (+17.1%) | +4.2u (+5.6%) |
| Tracked favorites, same filters | 34u | -5.4u (-15.8%) | -1.8u (-5.2%) |


### Shadow model v2 vs live v1 (games from 2026-12-17; v2 logged only, never alerted)

v2 = half of each team's 3-point shooting luck removed + a back-to-back rest term; its totals come from a separate fit with faster-moving pace ratings (params_v2.json). Backtest 2020-26: extra error vs the close 0.176 -> 0.129 pts/game (spreads), 0.242 -> 0.156 (totals).

| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |
| --- | --- | --- | --- | --- |
| Rule plays, v1 (live) | 13 | 5-8 (38.5%) | +0.73 | 52.5% |
| Rule plays, v2 (shadow) | 12 | 5-7 (41.7%) | +1.12 | 53.8% |
|   v2 only (v1 didn't flag) | 5 | 3-2 (60.0%) | +1.50 | 55.1% |
|   v1 only (v2 didn't flag) | 6 | 3-3 (50.0%) | +1.08 | 53.7% |
| Totals 6+ off DraftKings, v1 | 70 | 33-37 (47.1%) | +0.66 | 51.6% |
| Totals 6+ off DraftKings, v2 | 32 | 12-20 (37.5%) | +0.34 | 50.8% |

Every finished game since v2 started, each model's last pregame number (same games). Lower is better; positive difference = v2 better; t of 2+ is a clear difference.

| Average distance | Games | v1 | v2 | v1 minus v2 |
| --- | --- | --- | --- | --- |
| Spread: model to DraftKings close | 455 | 1.86 | 1.62 | +0.24 (t 5.3) |
| Spread: model to final margin | 455 | 9.82 | 9.75 | +0.07 (t 1.4) |
| Total: model to DraftKings close | 455 | 2.70 | 2.20 | +0.50 (t 8.2) |
| Total: model to final total | 455 | 13.45 | 13.38 | +0.07 (t 0.9) |

### Watch: fade the team whose star missed its last game (not played)

Star = top player by minutes, 28+ mpg, 18%+ of team points; bet against his team at DraftKings' opener / close. 2014-26: 27%+ stars 64.5% vs the open, 58.8% vs the close (all stars 54.7% / 52.5%). Tracked from 2026-12-23; earlier games are a look back.

| Games | Fades | vs DK open | vs DK close | Close moved toward the fade |
| --- | --- | --- | --- | --- |
| From 2026-12-23, star 27%+ of points | 0 | - | - | - |
| From 2026-12-23, all stars | 23 | 8-15 (34.8%) | 7-16 (30.4%) | +0.09 |
| Look back (before 2026-12-23), star 27%+ | 4 | 2-2 (50.0%) | 2-2 (50.0%) | +0.50 |
| Look back (before 2026-12-23), all stars | 87 | 42-45 (48.3%) | 46-41 (52.9%) | +0.38 |


### Play score: which plays are best (games from 2026-12-24; information only)

Top group = underdogs 4-5 pts off that score 0.9+ (v1 and v2 agree, found early, nobody important missing). On seasons the score hadn't seen: top group 68-46 (+1.04 line value), other 4-5s 163-166 (+0.35). Checked Jan 1 on two more, 2021-22 and 2022-23: top group 10-13 (+0.16), the rest 46-49 (+0.32), so not confirmed there. About 0.7 is needed to beat -110.

| Underdogs | n | Record | Line moved our way (pts) |
| --- | --- | --- | --- |
| **Top group, 4-5 pts off** | 7 | 6-1 (85.7%) | +1.29 |
| Other 4-5 pts off | 2 | 0-2 (0.0%) | +0.00 |
| Rule plays scoring 1.2+ | 2 | 0-2 (0.0%) | +3.00 |
| Rule plays scoring 0.6-1.2 | 3 | 1-2 (33.3%) | +0.83 |
| Rule plays scoring under 0.6 | 0 | - | - |


### Hot-shooting picks: bet against teams on lucky shooting (games from 2026-12-29)

Separate from the model's rule. Since Jan 1 they're on the Today page with one notification a morning; 1 unit each if you bet them, and no more than half a point worse than the morning number (a full point worse was only break-even over five seasons). Still a live test, graded here at the morning number.

Luck = points a game from threes and free throws above the shooters' usual rates, minus the same for opponents. When two teams are 4+ points apart, take the unlucky one if at least one sign agrees: **v2** is 3+ points off the line on that side, the lucky team is **missing players** (0.5+ points more), or its **own threes** are very hot (6+ points a game). Against the closing line in 2013-26: 2499-1992 (55.6%) with a sign, 51.5% without. At the best NY line on game-day mornings, 2021-22 to 2025-26: 1130-870 (56.5%), +7.9% a bet, ahead in all five seasons; DraftKings alone +5.1%. The signs were picked with some of those seasons in view, so expect less: about 54%. This season before tracking (Nov 12 - Dec 28, DraftKings' morning line): 136-109 with a sign, 230-215 without. Break-even is 52.4%. Judge it after about 150-200 graded picks: even the winning seasons had losing stretches of 9 to 18 units.

| Games | n | DraftKings line | Best NY line | Return at best NY line | Line moved our way (pts) |
| --- | --- | --- | --- | --- | --- |
| **With a sign (the pick)** | 14 | 5-9 (35.7%) | 5-9 (35.7%) | -31.5% | +0.29 |
| v2 agrees | 2 | 0-2 (0.0%) | 0-2 (0.0%) | -100.0% | +1.00 |
| Lucky team missing players | 10 | 5-5 (50.0%) | 5-5 (50.0%) | -4.1% | +0.20 |
| Lucky team's own threes very hot | 3 | 1-2 (33.3%) | 1-2 (33.3%) | -36.1% | +0.00 |
| No sign (for comparison) | 27 | 16-11 (59.3%) | 16-11 (59.3%) | +14.0% | +0.04 |

**Today's picks**

| Tip (ET) | Unlucky team | DraftKings | Best NY line | Luck gap | Why |
| --- | --- | --- | --- | --- | --- |
| 12:00 PM | Ohio State (away) vs Iowa | +3.5 | FanDuel +3.5 (-110) | 4.4 | recent absences hurt the opponent more (0.5 pts) |
| 1:00 PM | Clemson (away) vs NC State | +7.5 | Caesars +8 (-110) | 5.6 | recent absences hurt the opponent more (0.6 pts) |
| 2:15 PM | California (away) vs Duke | +16.5 | Bally Bet +17.5 (-107) | 4.9 | recent absences hurt the opponent more (1.7 pts) |
| 4:00 PM | UC Riverside (home) vs UC Santa Barbara | +7.5 | Fanatics +8 (-110) | 14.2 | opponent's own threes are very hot (7.6 pts a game) |
| 4:30 PM | Lindenwood (home) vs UT Martin | +6.5 | FanDuel +6.5 (-110) | 6.6 | recent absences hurt the opponent more (0.8 pts) |
| 4:30 PM | Eastern Illinois (home) vs Tennessee State | +13.5 | DraftKings +13.5 (-118) | 8.8 | v2 is 3.5 pts off the line |
| 5:00 PM | Arkansas-Pine Bluff (away) vs Alabama A&M | +12.5 | theScore Bet +12.5 (-110) | 7.1 | recent absences hurt the opponent more (3.0 pts) |
| 8:00 PM | Wisconsin (home) vs Illinois | +13.5 | Bally Bet +14.5 (-118) | 9.5 | recent absences hurt the opponent more (0.6 pts), opponent's own threes are very hot (6.1 pts a game) |
| 8:00 PM | North Dakota (away) vs UNLV | +16.5 | FanDuel +16.5 (-110) | 4.7 | recent absences hurt the opponent more (1.2 pts) |
| 8:00 PM | Pepperdine (away) vs Portland | -5.5 | DraftKings -5.5 (-117) | 5.9 | recent absences hurt the opponent more (0.8 pts) |


### 30-day tempo totals (games from 2026-12-19; logged only, never alerted)

v2's totals with faster-fading tempo: a game's weight halves every 30 days, last season counts as 2.5 games (params_t30.json). Backtest 2020-26: extra totals error vs the close 0.156 -> 0.130 pts/game; no gain in November, most from January on. Spreads are not affected.

Same 409 finished games for all three, last pregame number. Lower is better.

| Totals | Distance to DraftKings close | Extra error vs the close | 6+ off DraftKings | Line moved our way (pts) |
| --- | --- | --- | --- | --- |
| v1 | 2.74 | +0.35 | 30-37 (44.8%) | +0.75 |
| v2 | 2.22 | +0.33 | 10-20 (33.3%) | +0.43 |
| 30-day tempo | 2.25 | +0.31 | 15-18 (45.5%) | +0.52 |

30-day tempo better than v2 by +0.018 pts/game (t 0.4; 2+ is a clear difference).

Games graded: 2375 (2026-11-01 to 2027-01-01)

## Spreads

Mean absolute error, 2375 games: model 9.64, DraftKings close 9.28, open 9.41
Model minus close, average: -0.02

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 664-649 (50.6%) | 660-663 (49.9%) | 497 of 928 that moved |
| 2-4 pts | 343-387 (47.0%) | 370-353 (51.2%) | 309 of 512 that moved |
| 4-6 pts | 111-137 (44.8%) | 124-114 (52.1%) | 121 of 177 that moved |
| 6+ pts | 35-47 (42.7%) | 41-42 (49.4%) | 54 of 71 that moved |
| 2+ pts | 489-571 (46.1%) | 535-509 (51.2%) | 484 of 760 that moved |
| 4+ pts | 146-184 (44.2%) | 165-156 (51.4%) | 175 of 248 that moved |

## Totals

Mean absolute error, 2375 games: model 13.53, DraftKings close 13.11, open 13.34
Model minus close, average: -0.43

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 466-481 (49.2%) | 503-488 (50.8%) | 424 of 822 that moved |
| 2-4 pts | 391-307 (56.0%) | 381-382 (49.9%) | 358 of 639 that moved |
| 4-6 pts | 198-218 (47.6%) | 187-173 (51.9%) | 169 of 310 that moved |
| 6+ pts | 152-160 (48.7%) | 131-125 (51.2%) | 118 of 213 that moved |
| 2+ pts | 741-685 (52.0%) | 699-680 (50.7%) | 645 of 1162 that moved |
| 4+ pts | 350-378 (48.1%) | 318-298 (51.6%) | 287 of 523 that moved |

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
| All 4+ flags | 84 | 36-48 (42.9%) | +0.85 | 52.8% |
| Underdog, 4+ pts (first candidate) | 57 | 27-30 (47.4%) | +0.96 | 53.2% |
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
| Totals 6+ off DraftKings, v1 | 46 | 25-21 (54.3%) | +0.89 | 52.1% |
| Totals 6+ off DraftKings, v2 | 23 | 9-14 (39.1%) | +0.61 | 51.4% |

Every finished game since v2 started, each model's last pregame number (same games). Lower is better; positive difference = v2 better; t of 2+ is a clear difference.

| Average distance | Games | v1 | v2 | v1 minus v2 |
| --- | --- | --- | --- | --- |
| Spread: model to DraftKings close | 304 | 1.89 | 1.62 | +0.27 (t 4.9) |
| Spread: model to final margin | 304 | 10.15 | 10.16 | -0.01 (t -0.1) |
| Total: model to DraftKings close | 304 | 2.55 | 2.06 | +0.50 (t 6.7) |
| Total: model to final total | 304 | 13.59 | 13.55 | +0.04 (t 0.4) |

### Watch: fade the team whose star missed its last game (not played)

Star = top player by minutes, 28+ mpg, 18%+ of team points; bet against his team at DraftKings' opener / close. 2014-26: 27%+ stars 64.5% vs the open, 58.8% vs the close (all stars 54.7% / 52.5%). Tracked from 2026-12-23; earlier games are a look back.

| Games | Fades | vs DK open | vs DK close | Close moved toward the fade |
| --- | --- | --- | --- | --- |
| From 2026-12-23, star 27%+ of points | 0 | - | - | - |
| From 2026-12-23, all stars | 3 | 1-2 (33.3%) | 1-2 (33.3%) | +0.33 |
| Look back (before 2026-12-23), star 27%+ | 4 | 2-2 (50.0%) | 2-2 (50.0%) | +0.50 |
| Look back (before 2026-12-23), all stars | 87 | 42-45 (48.3%) | 46-41 (52.9%) | +0.48 |


### Play score: which plays are best (games from 2026-12-24; information only)

Top group = underdogs 4-5 pts off that score 0.9+ (v1 and v2 agree, found early, nobody important missing). On seasons the score hadn't seen: top group 68-46 (+1.04 line value), other 4-5s 163-166 (+0.35). About 0.7 is needed to beat -110.

| Underdogs | n | Record | Line moved our way (pts) |
| --- | --- | --- | --- |
| **Top group, 4-5 pts off** | 1 | 1-0 (100.0%) | +5.00 |
| Other 4-5 pts off | 0 | - | - |
| Rule plays scoring 1.2+ | 0 | - | - |
| Rule plays scoring 0.6-1.2 | 0 | - | - |
| Rule plays scoring under 0.6 | 0 | - | - |


### Watch: bet against teams on lucky shooting (games from 2026-12-29; not played)

Luck = points a game from threes and free throws above the shooters' usual rates, minus the same for opponents. When two teams are 4+ points apart, take the unlucky one if at least one sign agrees: **v2** is 3+ points off the line on that side, the lucky team is **missing players** (0.5+ points more), or its **own threes** are very hot (6+ points a game). Against the closing line in 2013-26: 2499-1992 (55.6%) with a sign, 51.5% without. This season before tracking (Nov 12 - Dec 28, DraftKings' morning line): 136-109 with a sign, 230-215 without. Break-even is 52.4%. Decide after about 150-200 graded picks.

No finished games yet.

**Being tracked today** (not plays)

| Tip (ET) | Unlucky team | DraftKings | Best NY line | Luck gap | Why |
| --- | --- | --- | --- | --- | --- |
| 2:00 PM | Texas A&M-Corpus Christi (away) vs Houston | +34.5 | BetRivers +34.5 (-109) | 4.9 | v2 is 4.5 pts off the line |
| 6:00 PM | Delaware State (away) vs Rutgers | +28.5 | Bally Bet +28.5 (-108) | 5.2 | opponent is missing more (0.9 pts) |
| 6:00 PM | South Carolina State (away) vs South Carolina | +25.5 | Bally Bet +26.5 (-118) | 7.0 | opponent is missing more (0.7 pts) |
| 7:00 PM | Mississippi Valley State (away) vs Baylor | +36.5 | DraftKings +36.5 (-105) | 9.7 | v2 is 4.1 pts off the line |
| 8:00 PM | UTSA (away) vs Minnesota | +21.5 | BetMGM +22.5 (-115) | 14.1 | opponent's own threes are very hot (6.8 pts a game) |
| 8:00 PM | East Texas A&M (away) vs Texas | +36.5 | BetMGM +36.5 (-105) | 7.2 | opponent is missing more (0.5 pts) |
| 8:00 PM | Alcorn State (away) vs Vanderbilt | +48.5 | Bally Bet +49.5 (-109) | 12.1 | opponent is missing more (0.8 pts), opponent's own threes are very hot (6.3 pts a game) |
| 8:00 PM | Chicago State (away) vs Northwestern | +15.5 | BetMGM +15.5 (-110) | 4.0 | opponent is missing more (0.6 pts) |
| 10:00 PM | San Diego State (away) vs UCLA | +9.5 | Bally Bet +9.5 (-110) | 4.9 | opponent is missing more (0.5 pts) |


### 30-day tempo totals (games from 2026-12-19; logged only, never alerted)

v2's totals with faster-fading tempo: a game's weight halves every 30 days, last season counts as 2.5 games (params_t30.json). Backtest 2020-26: extra totals error vs the close 0.156 -> 0.130 pts/game; no gain in November, most from January on. Spreads are not affected.

Same 258 finished games for all three, last pregame number. Lower is better.

| Totals | Distance to DraftKings close | Extra error vs the close | 6+ off DraftKings | Line moved our way (pts) |
| --- | --- | --- | --- | --- |
| v1 | 2.58 | +0.34 | 22-21 (51.2%) | +1.05 |
| v2 | 2.06 | +0.39 | 7-14 (33.3%) | +0.76 |
| 30-day tempo | 2.09 | +0.35 | 10-12 (45.5%) | +0.91 |

30-day tempo better than v2 by +0.037 pts/game (t 0.6; 2+ is a clear difference).

Games graded: 2224 (2026-11-01 to 2026-12-28)

## Spreads

Mean absolute error, 2224 games: model 9.68, DraftKings close 9.31, open 9.45
Model minus close, average: -0.03

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 620-604 (50.7%) | 614-611 (50.1%) | 450 of 857 that moved |
| 2-4 pts | 323-356 (47.6%) | 348-333 (51.1%) | 295 of 487 that moved |
| 4-6 pts | 106-131 (44.7%) | 123-107 (53.5%) | 115 of 170 that moved |
| 6+ pts | 35-47 (42.7%) | 41-42 (49.4%) | 54 of 71 that moved |
| 2+ pts | 464-534 (46.5%) | 512-482 (51.5%) | 464 of 728 that moved |
| 4+ pts | 141-178 (44.2%) | 164-149 (52.4%) | 169 of 241 that moved |

## Totals

Mean absolute error, 2224 games: model 13.56, DraftKings close 13.13, open 13.36
Model minus close, average: -0.41

| Disagreement | vs close | vs open | Line moved toward model |
| --- | --- | --- | --- |
| 0-2 pts | 431-456 (48.6%) | 465-462 (50.2%) | 395 of 770 that moved |
| 2-4 pts | 365-286 (56.1%) | 352-361 (49.4%) | 333 of 600 that moved |
| 4-6 pts | 187-202 (48.1%) | 173-161 (51.8%) | 157 of 288 that moved |
| 6+ pts | 144-151 (48.8%) | 127-118 (51.8%) | 113 of 206 that moved |
| 2+ pts | 696-639 (52.1%) | 652-640 (50.5%) | 603 of 1094 that moved |
| 4+ pts | 331-353 (48.4%) | 300-279 (51.8%) | 270 of 494 that moved |

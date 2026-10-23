# Economic policy strengthening, 2026-10-23

The target is stronger play in the main Rust UI, especially four-player games.
No neural checkpoint is promoted by this experiment. The September v2 policy is
frozen in `baseline.json`; all seats obey the same corrected Rust rules and only
the acting player's known cards are used for same-turn planning.

## Development

Development seeds start at 2026102300. Initial screening uses two seeds, all four
candidate seats, and one candidate against three frozen baseline opponents.
The one-factor candidates adjust development, income, cash, resources, products,
same-turn discount, second-action score cap, or frontier width. A second discard
choice per intent is also tested, including in combination with a wider frontier.
A small pilot is selection evidence only.
Promising candidates and combinations may be extended on development seeds.
Every completed game, including losses, shortfalls and low scores, is retained.

The baseline control plays one all-baseline game per seed, whose score vector
provides the counterfactual for every candidate seat. Score gains are averaged
within seeds before confidence intervals are computed. Repeating the identical
all-baseline game under seat rotations does not create independent evidence.

## Final gate (declared before viewing final seeds)

Freeze the selected candidate, configuration, and source hashes before running:

- Four-player fixed-opponent matches: seeds 2026102400..2026102423, every seat
  (96 games), against the frozen baseline.
- Four-player all-baseline and all-candidate self-play: the same 24 seeds, one
  game per policy per seed (48 games); analyze table mean and all seat scores.
- Two-player and three-player regression checks: eight seeds per count,
  2026102500..2026102507 and 2026102600..2026102607, rotating candidate seats.

Promote only if the four-player fixed-opponent paired VP gain and self-play
table-mean gain both have positive seed-group 95% bootstrap lower bounds, with
no new shortfall sessions or below-50 finishes. The fixed-opponent four-player
win share must exceed the all-baseline structural 25%. Two- and three-player
checks must show no mean loss greater than 3 VP and no new below-50 finishes or
shortfall sessions. If a player count regresses, retain its baseline settings.
Publish minimum scores and below-100 proportions even when the gate passes.

Final seeds are used once for the frozen choice. A failure is reported rather
than tuned against these seeds. Any further candidate needs fresh final seeds.
These are simulator comparisons, not a claim of expert-human strength.
Wider frontiers spend more computation. Timing is recorded under concurrent
machine load; an improvement is not an equal-computation algorithm comparison.

## Candidate selection, before final seeds

Select `wide16`: paired fixed-opponent gain +5.59375 VP over eight development
seed groups (32 rotated games), bootstrap interval [+2.46875, +9.1875].
All-candidate self-play gains +6.09375 VP per seat, interval
[+1.84375, +11.28125]. All weights, discount, cap, and discard-variant count stay
at baseline values. `wide32` has lower mean gain (+4.40625) with an interval
crossing zero, despite a higher observed win share and more computation.
The extra discard-variant development ablation may finish independently; it is
not eligible to replace this frozen choice after final testing begins.

## Reproduction

Build the release `rule_ai_match` example in the existing training container.
On Windows, `python training/tune_rule_economy.py screen` runs/resumes the pilot;
the `match`, `selfplay`, and `analyze` phases accept explicit `--names`,
`--players`, `--seed`, `--rounds`, and `--label` arguments. Both complete policy
configurations are saved in every report. All final runs must use explicit
frozen configuration files, even if the runtime defaults later change.

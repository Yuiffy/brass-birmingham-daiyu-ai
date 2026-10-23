# Main-game AI strengthening: discard preservation follow-up

This study evaluates the Rust economic policy used by the main game. The
candidate `wide16-discards2` expands 16 strategic first-action intents, with up
to two discard choices per intent, then evaluates one legal second action in
the same turn. The extra discard choice can preserve a card needed by that
second action. Economic weights remain at one; depth, discount and score cap
remain two, .65 and 18. No neural checkpoint changed.

The [first round](../economy-20261023/README.md) expanded 16 intents with only
one discard choice. It improved fixed-opponent scores but failed the required
self-play confidence bound and was not promoted. Both rounds are retained.
This follow-up used the already implemented second discard option, selected
on the original development seeds, followed by fresh final seeds. Its
[protocol](protocol.md) and [seed ranges](protocol.json) were frozen before
the final games. Final results must not be reused for further tuning.

## Development evidence

| Test | Seeds / games | Baseline mean | Candidate mean | Paired VP gain / seed-bootstrap 95% CI | Minimum / below 100 |
| --- | --- | ---: | ---: | --- | --- |
| Fixed baseline opponents | 8 / 32 rotated | 113.84 | 123.69 | +9.84 [+5.69, +14.81] | 77 / 2 of 32 |
| All-candidate self-play | 8 / 8 games, 32 scores | 113.84 | 122.41 | +8.56 [+2.84, +14.50] | 101 / 0 of 32 |

Neither development test had a candidate shortfall. Both lower bounds passed
the predeclared development selection rule. Raw controls and candidate reports
are in `development-reports.zip`; the fixed-opponent report originated in the
first study's output directory, before this follow-up was selected.

## Frozen evaluation

All 200 final games completed: 144 four-player games, 24 two-player games and
32 three-player games, including controls. The game/seat, configuration,
frozen-binary and official income/cash tiebreak audits passed. The predefined
promotion gate passed for all three player counts; the runtime default now
matches the entire frozen candidate configuration.

| Test | Rotated games | Candidate mean | Paired VP gain / seed-bootstrap 95% CI | Win share | Minimum / below 100 |
| --- | ---: | ---: | --- | ---: | --- |
| 4P fixed baseline opponents | 96 | 120.72 | +4.36 [+1.70, +7.17] | 30.21% | 85 / 7 of 96 |
| 4P all-candidate self-play | 24 games / 96 scores | 119.40 | +3.04 [+0.0104, +6.11] | n/a | 89 / 8 of 96 |
| 2P fixed baseline opponent | 16 | 159.19 | +10.06 [+5.19, +14.31] | 62.50% | 130 / 0 of 16 |
| 3P fixed baseline opponents | 24 | 142.63 | +7.17 [+2.38, +12.38] | 58.33% | 114 / 0 of 24 |

All tests have zero candidate shortfalls and no candidate finish below 50.
The self-play confidence lower bound is only +0.0104167 VP: it narrowly passes
the predeclared gate, so evidence of improved all-candidate table scores is
weak. This does not establish a large or universal four-player improvement.
There are still seven below-100 fixed-opponent finishes and eight below-100
self-play seat scores. No gate was relaxed and no holdout was extended.

`final-summary.json` contains the gate and seed-level paired gains;
`final-reports.zip` contains all seven raw control/candidate reports. The
default's parameters are 16 intents / two discards. The old 8 / one policy is
available through `RuleDecisionConfig::economic_v2()` and the `economy-v2`
match/benchmark profile. `deep()` is a distinct 32 / two diagnostic profile,
which has not been promoted or established stronger by this study. Omitted
fields in historical JSON configurations retain the old baseline defaults.

## Integration validation

The final promoted source passes `cargo test --all-targets --features
python-bindings -j 2`: 289 tests across 21 targets, including 137 library tests.
The three experiment-analysis unit tests, `cargo fmt --check`, and
`git diff --check` also pass. Exact whole-configuration tests compare the live
default and the retained baseline factory with their frozen JSON files. The
API handler regression analyzes and applies default recommendations in 2/3/4
players through the opening round and into a two-action turn, comparing its
cached recommendations and scores with the runtime policy directly. The
hidden-card regression also covers the second discard choice.

`validation.json` records commands, counts and tested source hashes;
`validation-reports.zip` retains the full Rust test log. Compiler warnings
remain in existing unrelated code. This is a source integration; no commit,
push, deployment or restart of existing game services was performed.

`frozen-manifest.json` records the executable hash, toolchain, base Git commit,
archive hash and all 76 source/configuration hashes. `frozen-source.zip` can be
overlaid on that base checkout, which supplies static board assets. Build with
the recorded toolchain, supplying both JSON configurations explicitly. The
runtime default may change after promotion; it is not a historical control.

```powershell
python training/tune_rule_economy.py match --study 20261023b --players 4 --seed 2026102700 --rounds 24 --label final-match --names wide16-discards2
python training/tune_rule_economy.py selfplay --study 20261023b --players 4 --seed 2026102700 --rounds 24 --label final-self --names wide16-discards2
python training/tune_rule_economy.py match --study 20261023b --players 2 --seed 2026102800 --rounds 8 --label final-match --names wide16-discards2
python training/tune_rule_economy.py match --study 20261023b --players 3 --seed 2026102900 --rounds 8 --label final-match --names wide16-discards2
python training/tune_rule_economy.py gate --study 20261023b --names wide16-discards2
```

Finish the four-player baseline control before starting self-play, allowing it
to reuse the same control. Commands resume completed reports after checking
their configuration and binary. Never start a duplicate of a live batch.

Paired gains compare candidate scores with the same seed and seat in a table
of baseline players; they are not margins over the strongest opponent.
Self-play compares all-player table means. Bootstrap resampling groups by
seed, preserving dependence between rotated seats. The sample comprises 24
four-player final seeds and eight final seeds for each other player count.
Wider search uses more computation; concurrent evaluation timings are not a
strict equal-budget speed comparison. These engine results establish no
human rating and do not test deep opponent-response planning.

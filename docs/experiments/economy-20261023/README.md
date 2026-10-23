# Main-game AI strengthening: first round, not promoted

This study strengthens the Rust economic policy used by the main game. The
selected candidate expands 16 strategic first actions instead of 8, retaining
the known-card, same-turn second-action search. Economic weights remain at
their September values. See `protocol.md` for the selection and final gates.

Development evidence for the selected `wide16` candidate:

| Test | Baseline mean | Candidate mean | Paired gain, seed-group 95% bootstrap CI |
| --- | ---: | ---: | --- |
| Fixed opponents, 8 seeds / 32 rotated games | 113.84 | 119.44 | +5.59 [+2.47, +9.19] |
| All-seat self-play, 8 seeds / 32 player scores | 113.84 | 119.94 | +6.09 [+1.84, +11.28] |

These are development results. Final evaluation was frozen before testing new
seeds. `frozen-manifest.json` records the candidate, binary, toolchain, archive,
and all 75 source/configuration hashes. The binary is a local output artifact.
To reproduce, overlay `frozen-source.zip` onto the recorded base Git checkout
(which supplies the original static board asset), then build the example with
the recorded compiler. Do not use subsequently changed runtime defaults for
either side; both frozen configurations are supplied explicitly.

Final test commands on the Windows host:

```powershell
python training/tune_rule_economy.py match --players 4 --seed 2026102400 --rounds 24 --label final-match --names wide16
python training/tune_rule_economy.py selfplay --players 4 --seed 2026102400 --rounds 24 --label final-self --names wide16
python training/tune_rule_economy.py match --players 2 --seed 2026102500 --rounds 8 --label final-match --names wide16
python training/tune_rule_economy.py match --players 3 --seed 2026102600 --rounds 8 --label final-match --names wide16
python training/tune_rule_economy.py gate --names wide16
```

Run the first command until its all-baseline control has completed before
starting self-play, so the same control is reused. The runner resumes completed
reports after checking configurations and the frozen binary. Do not restart a
still-running process merely because the host observation timed out.

All 200 final games completed and passed the game/seat, configuration, binary,
and official income/cash tiebreak audits. `final-summary.json` and
`final-reports.zip` retain all results.

| Final test | Games | Candidate mean | Paired gain / 95% CI | Minimum / below 100 |
| --- | ---: | ---: | --- | --- |
| 4P fixed opponents | 96 | 121.18 | +4.24 [+2.31, +6.23] | 89 / 7 of 96 |
| 4P all-seat self-play | 24 | 119.46 | +2.52 [-0.08, +5.07] | 87 / 6 of 96 seats |
| 2P fixed opponents | 16 | 155.88 | +3.56 [+0.56, +6.63] | 119 / 0 of 16 |
| 3P fixed opponents | 24 | 139.96 | +4.75 [+0.13, +9.04] | 113 / 0 of 24 |

Four-player fixed-opponent win share is 37.5%; no candidate shortfall sessions.
**No default promotion:** the four-player self-play lower confidence bound is
not positive. The other positive results do not override the required gate.

The follow-up in `../economy-20261023b/` tests the already implemented extra
discard choice on fresh final seeds, after its own self-play development screen.
Wider search spends more computation; neither study establishes a human rating.

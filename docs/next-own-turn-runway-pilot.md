# Next-own-turn liquidity pilot

The prior one-opponent policy switched from Loan to Link at seed 2026122002, seat 1, slot 69 (Railroad, £23, income £3); the resulting game scored 15 VP below its control. This is a diagnostic, not a causal estimate.

Opt-in `--candidate runway-pilot` leaves the baseline unchanged outside a last-slot Railroad decision with at least three cards, cash at most £30, and a loan versus a productive action within 3 base VP. It compares only those two best candidates in two shared, canonically sampled hidden worlds. Opponents execute legal moves under the shallow legacy policy until the candidate's next turn, up to 12 opponent slots; income shortfalls use the match runner's deterministic liquidation order. Early termination or horizon exhaustion on either side keeps the baseline. The continuation score combines the best immediate exact productive move with a low-cash penalty; the alternative must beat the initial score by at least 1 VP after the correction. No hidden assignment or actual game seed is used to generate worlds; simulated future choices may use the simulated cards a player would know at that time.

Use the same repeatable Rust interface as the previous pilot, with `--candidate runway-pilot` vs `economy` and `--opponent economy` in both arms. Use two or more fresh seeds and all four seat assignments to screen for usefulness; use separate held-out games and latency checks before deployment or training-label generation. Do not interpret a replay of the known failure as held-out evidence. No browser default is changed.

## First native results

Release diagnostic, seed 2026122002 seat 1: the pilot kept the baseline Loan at slot 69 and finished with the same 106 VP as economy, versus 91 under the original reply pilot.

First fresh screen: seeds 2026122091 and 2026122092, four seats each, three economy opponents and three workers. Candidate VP +1.25 and margin +2.5 on average; win share stayed 25%, candidate batch time per move 0.972 to 1.066 seconds. Seven final scoreboards were identical. One game accounted for all the gain (+10 own VP and +20 margin); this is not enough for deployment, training labels, or a strength claim.

### Reproduction and paired scoreboards

Run these against the same release binary:

    cargo build --release --offline --example rule_ai_match
    target/release/examples/rule_ai_match --players 4 --rounds 2 --seed 2026122091 --workers 3 --candidate economy --opponent economy --output economy.json
    target/release/examples/rule_ai_match --players 4 --rounds 2 --seed 2026122091 --workers 3 --candidate runway-pilot --opponent economy --output runway-pilot.json
    python scripts/compare_rule_ai_matches.py economy.json runway-pilot.json

| Deal seed | Candidate seat (zero-based) | Economy scoreboard | Runway scoreboard |
| --- | ---: | --- | --- |
| 2026122091 | 0 | 124, 129, 107, 115 | 124, 129, 107, 115 |
| 2026122091 | 1 | 124, 129, 107, 115 | 99, 139, 109, 114 |
| 2026122091 | 2 | 124, 129, 107, 115 | 124, 129, 107, 115 |
| 2026122091 | 3 | 124, 129, 107, 115 | 124, 129, 107, 115 |
| 2026122092 | 0 | 145, 120, 93, 112 | 145, 120, 93, 112 |
| 2026122092 | 1 | 145, 120, 93, 112 | 145, 120, 93, 112 |
| 2026122092 | 2 | 145, 120, 93, 112 | 145, 120, 93, 112 |
| 2026122092 | 3 | 145, 120, 93, 112 | 145, 120, 93, 112 |

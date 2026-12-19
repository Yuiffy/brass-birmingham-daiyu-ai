# Sampled replies and search distillation: Brass pilot

This experiment is opt-in in the native Rust match runner. The default browser policy and all trained policies are untouched. This is the first teacher candidate, not a trained model or a proven strength gain.

## What transfers from the other projects

- [Apotheosis technical report](https://sts-apotheosis.github.io/report-001.html): an exact headless simulator samples hidden outcomes from the observable information; every legal root action is compared across common worlds, not the actual seed. The report separates combat and macro horizons, initially trains online using a policy improved by search, then uses a stronger offline search to label selected trajectories and distills its soft policy; its combat stage combines KL with expected regret, while later macro training uses terminal win labels and an iteration over macro actions. The reported 93.53% greedy and 97.1% search figures are for the original Spire's Ironclad A20 Heart, not a Brass benchmark.
- [Spire Agent](https://github.com/AttemorySystem/spire-agent): exact state/actions and replay, simulator-backed MCTS for combat, and separate domain tools for the longer decisions. Reuse this division, not per-turn LLM calls.
- [Luck be a Landlord Codex Skill](https://github.com/sinthome768/luck-be-a-landlord-codex-skill/blob/main/play-luck-be-a-landlord/SKILL.md): validates a fresh state, exact candidate IDs, compares immediate feasibility against long-term fit, then executes and verifies one action. Its published token change is not a win-rate benchmark. Take the auditable decision loop, not its game-specific economics.

## Native prototype

Use the existing economic policy and exact Rust legality/transition path. On the last action slot only, shortlist up to six distinct intents, favoring diverse action families. Compare them under the same three samples from an order-canonicalized hidden-card multiset. Sampled opponents use the same shallow economic evaluator with their own sampled hands. After one exact opponent action, score the root player's public economic position and mean opponent secured points. Keep the existing own-turn search on earlier actions. An unsupported era/game transition or unsettled shortfall does not get an invented reply. One reply is deliberately not a full four-player round or an equilibrium.

Command (Linux or existing Docker Rust image):

    cargo run --release --example rule_ai_match -- --players 4 --seed 2026121901 --opening-only
    cargo run --release --example rule_ai_match -- --players 4 --rounds 1 --workers 2 --candidate reply-pilot --opponent economy
    cargo run --release --example rule_ai_match -- --players 4 --rounds 1 --workers 2 --candidate economy --opponent economy

For a paired diagnostic, pass the same explicit `--seed`, `--rounds`, `--workers`, and `--opponent economy` to both runs. Omit `--seat` to rotate through all four seats. Write each run via `--output` and compare the resulting JSON directly:

    python scripts/compare_rule_ai_matches.py control.json candidate.json

The comparator rejects mismatched seeds, seats, rules, and opponent settings; positive margin gain means the candidate closed the gap to the strongest opponent. Four seats on a deal are not four independent deals: the report gives the actual count of independent seeds and per-seed gains. It does not estimate confidence from a smoke sample. Keep the default policy; use the same Rust entrypoint for all comparisons, not the JS simulator.

## December 20 four-player diagnostic

Tested native release commit `491c059`: seeds 2026122001 and 2026122002, all four candidate seats per seed, three `economy` opponents, four workers, 8 games per arm. These are two independent deals, not a promotion sample or a browser timing benchmark.

| Metric | Economy control | Sampled reply pilot |
| --- | ---: | ---: |
| Mean candidate VP | 119.50 | 116.25 |
| Mean margin vs. best opposing VP | -9.375 | -14.000 |
| Win share under official tiebreaks | 25% | 25% |
| Mean candidate decision time in the batch | 0.708 s | 1.419 s |

Five of eight pairs diverged, first in the Railroad era. The mean margin dropped on both deals (-1.25 and -8.00 VP respectively). For seed 2026122002 seat 1, the first changed decision took a link instead of a loan; that game ended 15 VP below its paired control. This is a replay to inspect, not proof that the first move alone caused the loss. Baseline opponents also took longer in the pilot arm, so batch timing includes CPU contention and changed positions.

Do not promote or distill this teacher. Test a multi-opponent rollout to the next own turn with a bounded search budget and a value signal that distinguishes liquidity from short-term board gains. Compare on fresh seeds before using it to produce labels.

## Training follow-up

1. **Build the labels before training.** Freeze the current rule policy and one existing trained mode as comparators. Generate labeled, replayable four-seat positions from diverse rule and trained opponents in exact Rust games; version the rule implementation, opponent mixture and sampler. Pool positions by whole game and seed into train/validation/test, stratify Canal/Railroad and early/mid/end, and deliberately include thin cash, scarce beer, oversubscribed markets, final slots and era boundaries. Exclude live player information. A stronger teacher should use more paired worlds and several actual opponent turns with imperfect-information policies; don't select a different current move in each world.
2. **Provide a dense and an end-game objective.** Score near-term economic conversion/liquidity and action sequence separately from terminal official rank or fractional win share and VP margin. Terminal labels must be results from actual simulator completions. Give the learned policy legal action descriptors, own cards, visible board and public discard/turn information; no actual seed, scenario cards, or global private hands. Round-robin opponents, not a single self-play monoculture.
3. **Distill instead of feeding only one-hot winners.** Export exact action keys, each teacher Q estimate, common sample count and visitation/candidate coverage. A starting target is prior times exp(temperature-inverse times Q), normalized on the legal evaluated set; explicitly mask unevaluated actions, include diverse legal alternatives, and compare KL alone versus KL plus expected regret. Measure whether a cheap policy imitates a stronger search on untouched games before deciding whether to use it as a search prior. Extend the existing training schema intentionally; do not overload a field advertised as calibrated win probability.
4. **Promotion gate.** Unit tests: legal replay, duplicate aliases and hidden-order invariance, no model/endpoint dependency for the teacher. Frozen four-player paired test vs the promoted economic policy and explicit trained comparator on the same rotated seats/seeds; report seed-grouped interval, win share/rank, VP margin, low-tail results and p50/p95 end-to-end decision time. Require positive held-out paired improvement and a predeclared latency budget before changing any default. A small dataset/schema smoke is not a trained result.

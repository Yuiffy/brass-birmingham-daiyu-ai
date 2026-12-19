use rand::{rngs::StdRng, SeedableRng};
use super::{rank_rule_actions, ActionType, GamePhase, GameRunner, LegalAction, RuleActionScore, RuleDecisionConfig};
use crate::game::hidden_information::determinize_hidden_information_canonical;

fn productive(kind: ActionType) -> bool {
    matches!(kind, ActionType::BuildBuilding | ActionType::BuildRailroad | ActionType::BuildDoubleRailroad | ActionType::Sell)
}

/// Opt-in Railway liquidity probe: compare one close loan/spend pair only.
pub fn rank_runway_actions(runner: &GameRunner, config: &RuleDecisionConfig) -> Result<Vec<RuleActionScore>, String> {
    let mut ranks = rank_rule_actions(runner, config)?;
    let actor = runner.framework.current_player;
    let mut root = runner.clone();
    root.start_turn();
    let player = &root.framework.board.state.players[actor];
    if root.game_phase != GamePhase::Railroad || root.actions_remaining_in_turn != 1
        || player.money > 30 || player.hand.cards.len() < 3 {
        return Ok(ranks);
    }
    let best = ranks[0].action.intent.action_type;
    let Some(other) = ranks.iter().position(|entry| {
        let kind = entry.action.intent.action_type;
        if best == ActionType::Loan { productive(kind) }
        else { productive(best) && kind == ActionType::Loan }
    }) else { return Ok(ranks) };
    if ranks[0].score - ranks[other].score > 3.0 { return Ok(ranks) }
    let mut rng = StdRng::seed_from_u64(0xC26D_1220 ^ (u64::from(root.turn_count) << 16) ^ actor as u64);
    let mut delta = 0.0;
    let shallow = RuleDecisionConfig { lookahead_depth: 1, ..config.clone() };
    for _ in 0..2 {
        let mut world = root.clone();
        determinize_hidden_information_canonical(&mut world, actor, &mut rng)?;
        let first = next_value(&world, actor, &ranks[0].action, &shallow)?;
        let second = next_value(&world, actor, &ranks[other].action, &shallow)?;
        let (Some(first), Some(second)) = (first, second) else { return Ok(ranks) };
        delta += second - first;
    }
    let correction = 0.25 * delta;
    if ranks[other].score + correction > ranks[0].score + 1.0 {
        let mut winner = ranks.remove(other);
        winner.score += correction;
        winner.breakdown.lookahead += correction;
        winner.breakdown.total = winner.score;
        ranks.insert(0, winner);
    }
    Ok(ranks)
}

fn next_value(world: &GameRunner, actor: usize, action: &LegalAction, shallow: &RuleDecisionConfig) -> Result<Option<f64>, String> {
    let mut next = world.clone();
    let opponent = RuleDecisionConfig::legacy();
    action.apply(&mut next)?;
    for slot in 0..=12 {
        if next.game_phase != GamePhase::Railroad || next.is_game_finished() { return Ok(None) }
        for session in next.take_shortfall_sessions() {
            let mut tiles = session.removable_tiles.clone();
            tiles.sort_by_key(|tile| (tile.liquidation_value, tile.build_location_idx));
            next.resolve_shortfall_with_tiles(session, tiles.into_iter().map(|tile| tile.build_location_idx).collect());
        }
        let legal = next.start_turn();
        if next.framework.current_player == actor {
            let gain = if legal.iter().copied().any(productive) {
                rank_rule_actions(&next, shallow)?.iter().find(|entry|
                    productive(entry.action.intent.action_type)).map_or(0.0, |entry| entry.score.clamp(0.0, 10.0))
            } else { 0.0 };
            let player = &next.framework.board.state.players[actor];
            let reserve = 12.0 + f64::from((-player.get_income_amount(player.income_level)).max(0));
            return Ok(Some(gain - 0.5 * (reserve - f64::from(player.money)).max(0.0)));
        }
        if slot == 12 { return Ok(None) }
        if legal.is_empty() {
            next.end_action_slot();
            if next.actions_remaining_in_turn == 0 { next.end_turn(); }
        } else {
            rank_rule_actions(&next, &opponent)?[0].action.apply(&mut next)?;
        }
    }
    Ok(None)
}

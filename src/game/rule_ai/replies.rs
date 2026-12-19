use rand::rngs::StdRng;
use rand::SeedableRng;

use super::{economy, rank_rule_actions, snapshot, RuleActionScore, RuleDecisionConfig};
use crate::game::hidden_information::determinize_hidden_information_canonical;
use crate::game::runner::GameRunner;
use crate::game::search::potential_era_victory_points;

const SAMPLE_COUNT: usize = 3;
const FRONTIER_SIZE: usize = 6;

#[derive(Debug, Clone, PartialEq)]
pub struct ReplyActionScore {
    pub candidate: RuleActionScore,
    pub mean_reply_value: f64,
    pub sampled_replies: usize,
}

impl ReplyActionScore {
    pub fn score(&self) -> f64 {
        self.candidate.score + 0.5 * self.mean_reply_value
    }
}

/// One sampled next-opponent action, only after our final action slot. All
/// candidates share the same hidden worlds. The opponent's policy sees only its
/// own sampled hand; our value sees only public results and public hand sizes.
pub fn rank_reply_actions(
    runner: &GameRunner,
    base: &RuleDecisionConfig,
) -> Result<Vec<ReplyActionScore>, String> {
    let actor = runner.framework.current_player;
    let mut root = runner.clone();
    root.start_turn();
    let mut ranked: Vec<_> = rank_rule_actions(runner, base)?
        .into_iter()
        .map(|candidate| ReplyActionScore {
            candidate,
            mean_reply_value: 0.0,
            sampled_replies: 0,
        })
        .collect();
    if root.actions_remaining_in_turn != 1 || ranked.len() < 2 {
        return Ok(ranked);
    }
    let seed = 0xB2A5_2026_1219u64 ^ (u64::from(root.turn_count) << 16) ^ actor as u64;
    let mut rng = StdRng::seed_from_u64(seed);
    let worlds = (0..SAMPLE_COUNT)
        .map(|_| {
            let mut world = root.clone();
            determinize_hidden_information_canonical(&mut world, actor, &mut rng)?;
            Ok(world)
        })
        .collect::<Result<Vec<_>, String>>()?;

    // Start with the strongest distinct intents, but reserve remaining slots
    // for an alternate family rather than letting discard aliases fill them.
    let mut frontier = Vec::with_capacity(FRONTIER_SIZE);
    let mut intents = std::collections::HashSet::new();
    let mut families = Vec::new();
    for (index, entry) in ranked.iter().enumerate() {
        let action = &entry.candidate.action;
        if (frontier.len() < 3 || !families.contains(&action.root))
            && intents.insert(action.card_invariant_key())
        {
            frontier.push(index);
            families.push(action.root);
            if frontier.len() == FRONTIER_SIZE {
                break;
            }
        }
    }
    for (index, entry) in ranked.iter().enumerate() {
        if frontier.len() == FRONTIER_SIZE {
            break;
        }
        if intents.insert(entry.candidate.action.card_invariant_key()) {
            frontier.push(index);
        }
    }

    let opponent = RuleDecisionConfig {
        lookahead_depth: 1,
        ..base.clone()
    };
    for &index in &frontier {
        let entry = &mut ranked[index];
        let mut total = 0.0;
        for world in &worlds {
            let mut next = world.clone();
            entry.candidate.action.apply(&mut next)?;
            if next.is_game_finished()
                || next.game_phase != world.game_phase
                || next.has_pending_shortfall()
                || next.framework.current_player == actor
                || next.start_turn().is_empty()
            {
                continue;
            }
            let before = public_reply_value(&next, actor);
            let replies = rank_rule_actions(&next, &opponent)?;
            replies[0].action.apply(&mut next)?;
            if !next.has_pending_shortfall() {
                total += (public_reply_value(&next, actor) - before).clamp(-12.0, 12.0);
                entry.sampled_replies += 1;
            }
        }
        // Absent reply (end of game/era or forced settlement) is a neutral
        // world, not a reason to reweight the remaining trials.
        entry.mean_reply_value = total / SAMPLE_COUNT as f64;
    }
    if frontier.iter().all(|&index| ranked[index].sampled_replies == 0) {
        return Ok(ranked);
    }
    let mut pilot: Vec<_> = frontier.into_iter().map(|i| ranked[i].clone()).collect();
    pilot.sort_by(|left, right| {
        right.score().total_cmp(&left.score()).then_with(|| {
            left.candidate.action.key().cmp(&right.candidate.action.key())
        })
    });
    Ok(pilot)
}

fn public_reply_value(runner: &GameRunner, actor: usize) -> f64 {
    let state = &runner.framework.board.state;
    let potential = if runner.is_game_finished() {
        vec![0; state.players.len()]
    } else {
        potential_era_victory_points(runner)
    };
    let opponent_mean = state.players.iter().enumerate()
        .filter(|(index, _)| *index != actor)
        .map(|(index, player)| f64::from(player.victory_points) + f64::from(potential[index]))
        .sum::<f64>() / (state.players.len() - 1) as f64;
    let value = economy::value(runner, actor, &snapshot(runner, actor));
    value.reply_score() - 0.35 * opponent_mean
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::legal_actions::enumerate_legal_actions;

    #[test]
    fn opening_uses_legal_replayable_actions_and_is_hidden_permutation_invariant() {
        let mut root = GameRunner::new(4, Some(2026121901));
        root.start_turn();
        let actor = root.framework.current_player;
        let opponent = (actor + 1) % 4;
        let legal = enumerate_legal_actions(&root).unwrap();
        let mut changed = root.clone();
        let state = &mut changed.framework.board.state;
        state.deck.cards.reverse();
        std::mem::swap(&mut state.deck.cards[0], &mut state.players[opponent].hand.cards[0]);
        let config = RuleDecisionConfig::default();
        let original = rank_reply_actions(&root, &config).unwrap();
        let permuted = rank_reply_actions(&changed, &config).unwrap();
        assert_eq!(original, permuted);
        assert!(original.iter().any(|entry| entry.sampled_replies > 0));
        assert!(original.len() <= FRONTIER_SIZE);
        for entry in original {
            assert!(legal.contains(&entry.candidate.action));
            entry.candidate.action.apply(&mut root.clone()).unwrap();
        }
    }

    #[test]
    fn earlier_slot_preserves_the_default_order() {
        let mut root = GameRunner::new(4, Some(2026121902));
        root.start_turn();
        root.actions_remaining_in_turn = 2;
        let config = RuleDecisionConfig::default();
        let expected = rank_rule_actions(&root, &config).unwrap();
        let actual = rank_reply_actions(&root, &config).unwrap().into_iter()
            .map(|entry| entry.candidate).collect::<Vec<_>>();
        assert_eq!(actual, expected);
    }
}

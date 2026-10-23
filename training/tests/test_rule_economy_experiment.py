from __future__ import annotations

import unittest

from training.tune_rule_economy import audit_report, compare


class RuleEconomyAnalysisTests(unittest.TestCase):
    def test_report_audit_checks_tiebreaks_and_rejects_duplicate_games(self):
        game = {
            "seed": 10, "candidate_seat": 0, "scores": [100, 100],
            "final_income_levels": [10, 10], "final_money": [20, 30],
            "shortfalls_by_player": [0, 0], "shortfalls": 0, "win_share": 0,
        }
        report = {"players": 2, "base_seed": 10, "rounds": 1, "games": [game],
                  "mean_candidate_vp": 100, "win_share": 0}
        audit_report(report, 2, 10, 1, False)
        game["win_share"] = 1
        with self.assertRaisesRegex(RuntimeError, "tiebreak"):
            audit_report(report, 2, 10, 1, False)
        game["win_share"] = 0
        report["games"].append(game.copy())
        with self.assertRaisesRegex(RuntimeError, "duplicated"):
            audit_report(report, 2, 10, 1, False)

    def test_selfplay_compares_all_seats_instead_of_only_seat_zero(self):
        baseline = {"games": [{"seed": 10, "scores": [100, 120, 140, 160]}]}
        report = {
            "games": [{"seed": 10, "candidate_seat": 0, "scores": [160, 100, 120, 140]}],
            "candidate_shortfalls": 0,
            "all_shortfalls": 1,
            "candidate_ms_per_action": 1,
        }
        result = compare(report, baseline, selfplay=True)
        self.assertEqual(result["mean_vp"], 130)
        self.assertEqual(result["paired_gain"], 0)
        self.assertEqual(result["shortfalls"], 1)
        self.assertIsNone(result["win_share"])

    def test_rotated_seats_are_grouped_by_seed_before_bootstrap(self):
        baseline = {"games": [{"seed": seed, "scores": [100] * 4} for seed in [10, 11]]}
        games = []
        for seed, gain in [(10, 2), (11, 4)]:
            for seat in range(4):
                scores = [100] * 4
                scores[seat] += gain
                games.append({"seed": seed, "candidate_seat": seat, "scores": scores})
        report = {
            "games": games, "mean_candidate_vp": 103, "win_share": 1,
            "min_candidate_vp": 102, "candidate_under_100": 0,
            "candidate_shortfalls": 0, "candidate_ms_per_action": 1,
        }
        result = compare(report, baseline)
        self.assertEqual(result["seed_groups"], 2)
        self.assertEqual(result["paired_gain"], 3)
        self.assertEqual(result["paired_gain_ci95"], [2, 4])


if __name__ == "__main__":
    unittest.main()

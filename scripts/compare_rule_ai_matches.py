"""Compare two rule_ai_match JSON reports on identical seeds and seats."""
import argparse
import json
import statistics
from pathlib import Path


def compare(control, candidate):
    for key in ("players", "rules", "rounds", "base_seed", "workers", "opponent", "opponent_config"):
        if control[key] != candidate[key]:
            raise ValueError(f"Reports disagree on {key}")

    def keyed(report):
        rows = {(g["seed"], g["candidate_seat"]): g for g in report["games"]}
        if len(rows) != len(report["games"]) or not rows:
            raise ValueError("Expected unique, nonempty seed/seat rows")
        return rows

    a, b = keyed(control), keyed(candidate)
    if a.keys() != b.keys():
        raise ValueError("Reports do not contain identical seed/seat pairs")
    rows = []
    for seed, seat in sorted(a):
        u, v = a[seed, seat], b[seed, seat]
        for row in (u, v):
            if not 0 <= seat < control["players"] or len(row["scores"]) != control["players"]:
                raise ValueError(f"Invalid score vector for {seed}/{seat}")
        rows.append({
            "seed": seed,
            "seat": seat,
            "control_scores": u["scores"],
            "candidate_scores": v["scores"],
            "vp_gain": v["scores"][seat] - u["scores"][seat],
            "margin_gain": v["margin"] - u["margin"],
            "win_share_gain": v["win_share"] - u["win_share"],
        })
    by_seed = {}
    for row in rows:
        by_seed.setdefault(row["seed"], []).append(row)
    seat_sets = [{row["seat"] for row in group} for group in by_seed.values()]
    if any(seats != seat_sets[0] for seats in seat_sets):
        raise ValueError("Each seed must cover the same seats")
    seed_margins = {str(seed): statistics.mean(row["margin_gain"] for row in group)
                    for seed, group in by_seed.items()}
    return {
        "control": control["candidate"],
        "candidate": candidate["candidate"],
        "opponent": control["opponent"],
        "independent_seeds": len(by_seed),
        "paired_games": len(rows),
        "mean_vp_gain": statistics.mean(row["vp_gain"] for row in rows),
        "mean_margin_gain": statistics.mean(seed_margins.values()),
        "seed_margin_gains": seed_margins,
        "control_win_share": control["win_share"],
        "candidate_win_share": candidate["win_share"],
        "control_ms_per_action": control["candidate_ms_per_action"],
        "candidate_ms_per_action": candidate["candidate_ms_per_action"],
        "identical_final_scoreboards": sum(row["control_scores"] == row["candidate_scores"] for row in rows),
        "pairs": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("control", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    result = compare(json.loads(args.control.read_text(encoding="utf-8")),
                     json.loads(args.candidate.read_text(encoding="utf-8")))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

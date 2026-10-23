"""Reproducible rule-policy experiments against a frozen configuration.

Run on the Windows host; the existing training container supplies Rust binaries.
Each finished report is retained, so interrupted batches resume without replaying
completed games. Development and final seeds are deliberately disjoint.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import pathlib
import subprocess
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "strength-20261023"
ARTIFACTS = ROOT / "docs" / "experiments" / "economy-20261023"
DOCKER = pathlib.Path("C:/Program Files/Docker/Docker/resources/bin/docker.exe")
CONTAINER = "fast-brass-gpu-training"
BINARY = "target/linux/release/examples/rule_ai_match"


def save(path: pathlib.Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def normalized(config: dict) -> dict:
    result = copy.deepcopy(config)
    result.setdefault("lookahead_discard_variants", 1)
    result.setdefault("lookahead_max_gain", 18.0)
    return result


def digest(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze(name: str) -> None:
    manifest_path = ARTIFACTS / "frozen-manifest.json"
    if manifest_path.exists():
        raise RuntimeError("final candidate already frozen; do not overwrite its evidence")
    binary = OUT / "rule_ai_match-frozen"
    binary.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(DOCKER), "exec", CONTAINER, "cp", BINARY,
                    binary.relative_to(ROOT).as_posix()], check=True, cwd=ROOT)
    paths = sorted((ROOT / "src").rglob("*.rs"))
    paths += sorted((ROOT / "tests").glob("*.rs"))
    paths += [ROOT / "Cargo.toml", ROOT / "Cargo.lock",
              ROOT / "examples" / "rule_ai_match.rs", pathlib.Path(__file__).resolve(),
              ROOT / "training" / "tests" / "test_rule_economy_experiment.py",
              ARTIFACTS / "baseline.json", ARTIFACTS / f"{name}.json", ARTIFACTS / "protocol.md"]
    if (ARTIFACTS / "protocol.json").exists():
        paths.append(ARTIFACTS / "protocol.json")
    archive = ARTIFACTS / "frozen-source.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as target:
        for path in paths:
            target.write(path, path.relative_to(ROOT).as_posix())
    manifest = {
        "candidate": name,
        "base_git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "binary": binary.relative_to(ROOT).as_posix(),
        "binary_sha256": digest(binary),
        "archive_sha256": digest(archive),
        "build_command": "cargo build --release --example rule_ai_match",
        "rustc": subprocess.check_output([str(DOCKER), "exec", CONTAINER, "rustc", "--version"], text=True).strip(),
        "sources": {p.relative_to(ROOT).as_posix(): digest(p) for p in paths},
    }
    save(manifest_path, manifest)
    print(f"frozen {name}: {manifest['binary_sha256']}", flush=True)


def prepare() -> None:
    if (ARTIFACTS / "frozen-manifest.json").exists():
        raise RuntimeError("do not modify configurations after the final freeze")
    source = ARTIFACTS / "baseline.json"
    if source.exists():
        baseline = normalized(json.loads(source.read_text(encoding="utf-8-sig")))
    else:
        source = ROOT / "output" / "economy-v2-heldout-4p.json"
        baseline = normalized(json.loads(source.read_text(encoding="utf-8-sig"))["config"])
    baseline["economic_weights"] = dict.fromkeys(
        ["products", "resources", "income", "cash", "network", "development"], 1.0
    )
    variants = {"baseline": baseline}
    for name, field, weight in [
        ("development050", "development", .5),
        ("income065", "income", .65),
        ("cash065", "cash", .65),
        ("resources065", "resources", .65),
        ("products140", "products", 1.4),
        ("development150", "development", 1.5),
        ("income140", "income", 1.4),
        ("cash140", "cash", 1.4),
        ("resources140", "resources", 1.4),
        ("products070", "products", .7),
    ]:
        config = copy.deepcopy(baseline)
        config["economic_weights"][field] = weight
        variants[name] = config
    for name, field, value in [
        ("planning100", "lookahead_discount", 1.0),
        ("planning035", "lookahead_discount", .35),
        ("wide16", "lookahead_branching", 16),
        ("wide32", "lookahead_branching", 32),
        ("wide64", "lookahead_branching", 64),
        ("discards2", "lookahead_discard_variants", 2),
        ("cap36", "lookahead_max_gain", 36.0),
    ]:
        config = copy.deepcopy(baseline)
        config[field] = value
        variants[name] = config
    combined = copy.deepcopy(variants["wide16"])
    combined["lookahead_discard_variants"] = 2
    variants["wide16-discards2"] = combined
    combined = copy.deepcopy(variants["wide16"])
    combined["lookahead_max_gain"] = 36.0
    variants["wide16-cap36"] = combined
    for name, config in variants.items():
        target = ARTIFACTS / f"{name}.json"
        if target.exists() and normalized(json.loads(target.read_text())) != config:
            raise RuntimeError(f"refuse to overwrite frozen config {target}")
        save(target, config)


def run(name: str, players: int, seed: int, rounds: int, seat: int | None,
        label: str, opponent: str = "baseline") -> dict:
    path = OUT / f"{label}-{players}p-{name}.json"
    if path.exists():
        report = json.loads(path.read_text())
        candidate_config = json.loads((ARTIFACTS / f"{name}.json").read_text())
        opponent_config = json.loads((ARTIFACTS / f"{opponent}.json").read_text())
        if (report["base_seed"] != seed or report["rounds"] != rounds
                or normalized(report["config"]) != normalized(candidate_config)
                or normalized(report.get("opponent_config", {})) != normalized(opponent_config)
                or len(report["games"]) != rounds * (players if seat is None else 1)):
            raise RuntimeError(f"report does not match requested experiment: {path}")
        if label.startswith("final") and report.get("frozen_binary_sha256") != digest(ROOT / BINARY):
            raise RuntimeError(f"report used a different binary: {path}")
        print(f"reuse {path.name}", flush=True)
        return report
    command = [str(DOCKER), "exec", CONTAINER,
               BINARY,
               "--players", str(players), "--seed", str(seed),
               "--rounds", str(rounds), "--workers", "4",
               "--candidate-config", (ARTIFACTS / f"{name}.json").relative_to(ROOT).as_posix(),
               "--opponent-config", (ARTIFACTS / f"{opponent}.json").relative_to(ROOT).as_posix(),
               "--output", path.relative_to(ROOT).as_posix()]
    if seat is not None:
        command.extend(["--seat", str(seat)])
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"start {path.name}: {rounds} seeds", flush=True)
    with path.with_suffix(".log").open("w", encoding="utf-8") as log:
        subprocess.run(command, cwd=ROOT, stdout=log, stderr=log, check=True)
    report = json.loads(path.read_text())
    if label.startswith("final"):
        report["frozen_binary_sha256"] = digest(ROOT / BINARY)
        save(path, report)
    print(f"done {path.name}: VP={report['mean_candidate_vp']:.3f} "
          f"wins={report['win_share']:.3f} min={report['min_candidate_vp']}", flush=True)
    return report


def compare(report: dict, baseline: dict, selfplay: bool = False) -> dict:
    import numpy as np

    controls = {game["seed"]: game for game in baseline["games"]}
    groups: dict[int, list[float]] = {}
    for game in report["games"]:
        seat = game["candidate_seat"]
        if selfplay:
            gain = np.mean(game["scores"]) - np.mean(controls[game["seed"]]["scores"])
        else:
            gain = game["scores"][seat] - controls[game["seed"]]["scores"][seat]
        groups.setdefault(game["seed"], []).append(gain)
    gains = np.array([np.mean(values) for values in groups.values()])
    rng = np.random.default_rng(20261023)
    bootstrap = rng.choice(gains, size=(20000, len(gains)), replace=True).mean(axis=1)
    return {
        "selfplay": selfplay,
        "mean_vp": float(np.mean([g["scores"] for g in report["games"]])) if selfplay else report["mean_candidate_vp"],
        "win_share": None if selfplay else report["win_share"],
        "minimum": min(min(g["scores"]) for g in report["games"]) if selfplay else report["min_candidate_vp"],
        "under100": sum(v < 100 for g in report["games"] for v in g["scores"]) if selfplay else report["candidate_under_100"],
        "shortfalls": report["all_shortfalls"] if selfplay else report["candidate_shortfalls"],
        "seed_groups": len(gains),
        "paired_gain": float(gains.mean()),
        "paired_gain_ci95": np.quantile(bootstrap, [.025, .975]).tolist(),
        "ms_per_action": report["candidate_ms_per_action"],
        "seed_gains": {str(seed): float(np.mean(values)) for seed, values in groups.items()},
    }


def audit_report(report: dict, players: int, seed: int, rounds: int, rotated: bool) -> None:
    expected = {(s, seat) for s in range(seed, seed + rounds)
                for seat in (range(players) if rotated else [0])}
    observed = [(game["seed"], game["candidate_seat"]) for game in report["games"]]
    if len(observed) != len(expected) or set(observed) != expected:
        raise RuntimeError("missing, duplicated, or unexpected game/seat in final report")
    if (report["players"], report["base_seed"], report["rounds"]) != (players, seed, rounds):
        raise RuntimeError("final experiment header mismatch")
    scores = []
    wins = []
    for game in report["games"]:
        if any(len(game[field]) != players for field in
               ["scores", "final_income_levels", "final_money", "shortfalls_by_player"]):
            raise RuntimeError("incomplete final player vector")
        keys = list(zip(game["scores"], game["final_income_levels"], game["final_money"]))
        winners = [seat for seat, key in enumerate(keys) if key == max(keys)]
        seat = game["candidate_seat"]
        expected_win = 1 / len(winners) if seat in winners else 0
        if not math.isclose(game["win_share"], expected_win):
            raise RuntimeError("official income/cash tiebreak does not match win credit")
        if game["shortfalls"] != game["shortfalls_by_player"][seat]:
            raise RuntimeError("shortfall totals do not match candidate seat")
        scores.append(game["scores"][seat])
        wins.append(expected_win)
    if not math.isclose(report["mean_candidate_vp"], sum(scores) / len(scores)):
        raise RuntimeError("reported mean does not match all completed games")
    if not math.isclose(report["win_share"], sum(wins) / len(wins)):
        raise RuntimeError("reported win share does not match official results")


def final_gate(name: str) -> None:
    manifest = json.loads((ARTIFACTS / "frozen-manifest.json").read_text())
    if name != manifest["candidate"]:
        raise RuntimeError("final gate must evaluate the preselected candidate")
    for policy in ["baseline", name]:
        relative = (ARTIFACTS / f"{policy}.json").relative_to(ROOT).as_posix()
        if digest(ROOT / relative) != manifest["sources"][relative]:
            raise RuntimeError("frozen policy configuration changed after selection")
    reports: dict[str, dict] = {}
    summaries = {}
    protocol_path = ARTIFACTS / "protocol.json"
    protocol = json.loads(protocol_path.read_text()) if protocol_path.exists() else {
        "final": {"4": {"seed": 2026102400, "rounds": 24},
                  "2": {"seed": 2026102500, "rounds": 8},
                  "3": {"seed": 2026102600, "rounds": 8}}}
    for players in [4, 2, 3]:
        seed, rounds = protocol["final"][str(players)]["seed"], protocol["final"][str(players)]["rounds"]
        for label, policy, rotated in [("final-control", "baseline", False),
                                       ("final-match", name, True)]:
            key = f"{label}-{players}p-{policy}"
            report = json.loads((OUT / f"{key}.json").read_text())
            audit_report(report, players, seed, rounds, rotated)
            reports[key] = report
        control = reports[f"final-control-{players}p-baseline"]
        candidate = reports[f"final-match-{players}p-{name}"]
        summaries[f"fixed_{players}p"] = compare(candidate, control)
    key = f"final-self-4p-{name}"
    report = json.loads((OUT / f"{key}.json").read_text())
    audit_report(report, 4, protocol["final"]["4"]["seed"], protocol["final"]["4"]["rounds"], False)
    reports[key] = report
    control = reports["final-control-4p-baseline"]
    summaries["self_4p"] = compare(report, control, selfplay=True)
    for key, report in reports.items():
        if report.get("frozen_binary_sha256") != manifest["binary_sha256"]:
            raise RuntimeError(f"unfrozen final result: {key}")
        candidate_name = "baseline" if "control" in key else name
        expected_candidate = json.loads((ARTIFACTS / f"{candidate_name}.json").read_text())
        expected_opponent = expected_candidate if "self" in key else json.loads((ARTIFACTS / "baseline.json").read_text())
        if (normalized(report["config"]) != normalized(expected_candidate)
                or normalized(report["opponent_config"]) != normalized(expected_opponent)):
            raise RuntimeError(f"unexpected policy configuration: {key}")
    fixed = summaries["fixed_4p"]
    selfplay = summaries["self_4p"]
    four_player_gate = (fixed["paired_gain_ci95"][0] > 0
                        and selfplay["paired_gain_ci95"][0] > 0
                        and fixed["win_share"] > .25
                        and fixed["shortfalls"] == selfplay["shortfalls"] == 0
                        and fixed["minimum"] >= 50 and selfplay["minimum"] >= 50)
    player_gates = {"4": four_player_gate}
    for players in [2, 3]:
        summary = summaries[f"fixed_{players}p"]
        player_gates[str(players)] = (four_player_gate and summary["paired_gain"] >= -3
                                      and summary["shortfalls"] == 0 and summary["minimum"] >= 50)
    result = {"candidate": name, "frozen_binary_sha256": manifest["binary_sha256"],
              "passed_by_players": player_gates, "results": summaries,
              "limitations": ["simulator evidence, no human skill rating",
                              "wider search has a larger computation budget",
                              "bootstrap resamples seed groups, not rotated seats"]}
    save(ARTIFACTS / "final-summary.json", result)
    with zipfile.ZipFile(ARTIFACTS / "final-reports.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for key in reports:
            archive.write(OUT / f"{key}.json", f"{key}.json")
    print(json.dumps(result, indent=2), flush=True)


def main() -> None:
    global BINARY, OUT, ARTIFACTS
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("phase", choices=["prepare", "freeze", "gate", "screen", "match", "selfplay", "analyze"])
    parser.add_argument("--names", nargs="+", default=[
        "development050", "income065", "cash065", "resources065", "products140",
        "planning100", "planning035", "wide16"])
    parser.add_argument("--players", type=int, default=4)
    parser.add_argument("--seed", type=int, default=2026102300)
    parser.add_argument("--rounds", type=int, default=2)
    parser.add_argument("--label", default="pilot")
    parser.add_argument("--study", default="20261023")
    args = parser.parse_args()
    if not args.study.replace("-", "").isalnum():
        parser.error("study must be an alphanumeric experiment name, optionally with hyphens")
    OUT = ROOT / "output" / f"strength-{args.study}"
    ARTIFACTS = ROOT / "docs" / "experiments" / f"economy-{args.study}"
    if args.phase == "prepare":
        prepare()
        return
    if args.phase == "freeze":
        if len(args.names) != 1:
            raise RuntimeError("freeze exactly one selected candidate")
        freeze(args.names[0])
        return
    if args.phase == "gate":
        if len(args.names) != 1:
            raise RuntimeError("evaluate exactly one frozen final candidate")
        final_gate(args.names[0])
        return
    if args.label.startswith("final"):
        manifest = json.loads((ARTIFACTS / "frozen-manifest.json").read_text())
        BINARY = manifest["binary"]
        if digest(ROOT / BINARY) != manifest["binary_sha256"]:
            raise RuntimeError("frozen binary hash mismatch")
        for name in ["baseline", *args.names]:
            config_path = (ARTIFACTS / f"{name}.json").relative_to(ROOT).as_posix()
            if digest(ROOT / config_path) != manifest["sources"].get(config_path):
                raise RuntimeError("only the frozen candidate and baseline may use final seeds")
    control_label = "final-control" if args.label.startswith("final") else args.label + "-control"
    control = run("baseline", args.players, args.seed, args.rounds, 0, control_label)
    if args.phase in {"screen", "match", "selfplay"}:
        for name in args.names:
            run(name, args.players, args.seed, args.rounds,
                0 if args.phase == "selfplay" else None, args.label,
                name if args.phase == "selfplay" else "baseline")
    results = {}
    for name in args.names:
        path = OUT / f"{args.label}-{args.players}p-{name}.json"
        if path.exists():
            report = json.loads(path.read_text())
            selfplay = (name != "baseline" and normalized(report["config"])
                        == normalized(report.get("opponent_config", {})))
            results[name] = compare(report, control, selfplay)
    save(OUT / f"{args.label}-{args.players}p-summary.json", results)
    print(json.dumps(results, indent=2), flush=True)


if __name__ == "__main__":
    main()

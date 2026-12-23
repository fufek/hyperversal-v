"""HYPERVERSAL V command-line interface."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from hv5.problems.knapsack import Knapsack
from hv5.problems.maxcut import MaxCut
from hv5.io.graphml import graph_info, validate_graphml
from hv5.research.archive import initialize_experiment, list_experiments, read_experiment_manifest, verify_experiment


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hv5", description="HYPERVERSAL V research engine")
    sub = parser.add_subparsers(dest="command")
    validate = sub.add_parser("validate-graph", help="Validate a GraphML input")
    validate.add_argument("file")
    validate.add_argument("--ising", action="store_true", help="Require edge weights -1 or +1")
    info = sub.add_parser("graph-info", help="Show GraphML structure")
    info.add_argument("file")
    experiment = sub.add_parser("experiment", help="Manage reproducible experiments")
    exp_sub = experiment.add_subparsers(dest="experiment_command", required=True)
    init = exp_sub.add_parser("init")
    init.add_argument("--dataset", required=True)
    init.add_argument("--algorithm", required=True)
    init.add_argument("--seed", required=True, type=int)
    init.add_argument("--id")
    init.add_argument("--archive-root", default="research/experiments")
    verify = exp_sub.add_parser("verify")
    verify.add_argument("experiment_id")
    verify.add_argument("--archive-root", default="research/experiments")
    show = exp_sub.add_parser("show")
    show.add_argument("experiment_id")
    show.add_argument("--archive-root", default="research/experiments")
    listing = exp_sub.add_parser("list")
    listing.add_argument("--archive-root", default="research/experiments")
    return parser


def _smoke() -> None:
    graph = MaxCut(3, ((0, 1, 1.0), (1, 2, 2.0), (0, 2, 1.5)))
    _, cut = graph.exact_solve()
    bag = Knapsack((2, 3, 4), (3.0, 4.0, 5.0), 5)
    _, pack = bag.exact_solve()
    print(f"Max-Cut optimum: {cut.objective}")
    print(f"Knapsack optimum: {pack.objective}")


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        if args.command is None:
            _smoke()
            return 0
        if args.command == "validate-graph":
            result = validate_graphml(args.file, ising_weights=args.ising)
            print(json.dumps(result.to_dict(), indent=2))
            return 0 if result.valid else 2
        if args.command == "graph-info":
            result = graph_info(args.file)
            print(json.dumps(result, indent=2))
            return 0 if result["valid"] else 2
        if args.command == "experiment":
            if args.experiment_command == "init":
                path = initialize_experiment(args.dataset, args.algorithm, args.seed,
                                              args.archive_root, experiment_id=args.id)
                print(path)
                return 0
            if args.experiment_command == "verify":
                result = verify_experiment(args.experiment_id, args.archive_root)
                print(json.dumps(result, indent=2))
                return 0 if result["valid"] else 2
            if args.experiment_command == "show":
                manifest = read_experiment_manifest(args.experiment_id, args.archive_root)
                print(json.dumps(manifest, indent=2, sort_keys=True))
                return 0
            if args.experiment_command == "list":
                print(json.dumps(list_experiments(args.archive_root), indent=2))
                return 0
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"hv5: error: {exc}", file=sys.stderr)
        return 2
    parser.error("Unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

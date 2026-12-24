"""
cloud_runner.py — Entrypoint unificado para rodar scripts do Hevy Agent no GitHub Actions.
Garante status em `hevy_runs`, HEVY_RUN_START_TS e limpeza em caso de erro.

Uso:
  python -m scripts.cloud_runner self_healing
  python -m scripts.cloud_runner smart_clean
  python -m scripts.cloud_runner hunter_engine
  python -m scripts.cloud_runner profile_follower --target furkankadioglu --limit 50
  python -m scripts.cloud_runner workout_follower --workout-url https://hevy.com/workout/...
  python -m scripts.cloud_runner avatar_sync
  python -m scripts.cloud_runner engagement_sync
"""

import argparse
import os
import sys
import time

if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")

os.environ["HEVY_CLOUD_MODE"] = "1"
os.environ["HEVY_RUN_START_TS"] = str(time.time())

from scripts.supabase_store import set_run_status


def main():
    parser = argparse.ArgumentParser(description="Hevy Agent Cloud Runner")
    parser.add_argument("script", choices=[
        "self_healing",
        "smart_clean",
        "hunter_engine",
        "profile_follower",
        "workout_follower",
        "avatar_sync",
        "engagement_sync",
        "shapelist_sync",
    ])
    parser.add_argument("--target", default=None)
    parser.add_argument("--limit", default=None)
    parser.add_argument("--workout-url", default=None)
    args = parser.parse_args()

    set_run_status(args.script, "running")
    try:
        if args.script == "self_healing":
            from scripts import self_healing
            self_healing.main()
        elif args.script == "smart_clean":
            from scripts import followers_manager
            followers_manager.main()
        elif args.script == "hunter_engine":
            from scripts import hunter_engine
            hunter_engine.main()
        elif args.script == "profile_follower":
            from scripts import profile_follower
            profile_follower.main(args.target, args.limit)
        elif args.script == "workout_follower":
            from scripts import workout_follower
            if args.workout_url:
                sys.argv = ["workout_follower.py", args.workout_url]
            workout_follower.main()
        elif args.script == "avatar_sync":
            from scripts import avatar_sync
            avatar_sync.main()
        elif args.script == "engagement_sync":
            from scripts import engagement_sync
            engagement_sync.sync_engagement_now()
        elif args.script == "shapelist_sync":
            from scripts import shapelist_analyzer
            shapelist_analyzer.run(target_username=args.target or None)
    finally:
        set_run_status(args.script, "idle")


if __name__ == "__main__":
    main()

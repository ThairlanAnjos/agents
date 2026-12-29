"""
cloud_runner.py — Entrypoint unificado para rodar scripts e rotinas encadeadas do Hevy Agent no GitHub Actions.
Garante status em `hevy_runs`, HEVY_RUN_START_TS e limpeza em caso de erro.

Uso:
  python -m scripts.cloud_runner daily_sync      # self_healing -> engagement_sync -> avatar_sync
  python -m scripts.cloud_runner hunter_combo    # self_healing -> hunter_engine -> avatar_sync
  python -m scripts.cloud_runner self_healing
  python -m scripts.cloud_runner smart_clean
  python -m scripts.cloud_runner hunter_engine
  python -m scripts.cloud_runner profile_follower --target furkankadioglu --limit 50
  python -m scripts.cloud_runner workout_follower --workout-url https://hevy.com/workout/...
  python -m scripts.cloud_runner avatar_sync
  python -m scripts.cloud_runner engagement_sync
  python -m scripts.cloud_runner shapelist_sync --target tutamensetamon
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


def _run_step(name: str, args):
    os.environ["HEVY_RUN_START_TS"] = str(time.time())
    saved_argv = list(sys.argv)
    try:
        # Isola sys.argv para impedir conflito de argparse em sub-scripts (ex.: hunter_engine)
        sys.argv = [f"{name}.py"]
        if name == "self_healing":
            from scripts import self_healing
            self_healing.main()
        elif name == "smart_clean":
            from scripts import followers_manager
            followers_manager.main()
        elif name == "hunter_engine":
            from scripts import hunter_engine
            hunter_engine.main(argv=[])
        elif name == "profile_follower":
            from scripts import profile_follower
            profile_follower.main(args.target, args.limit)
        elif name == "workout_follower":
            from scripts import workout_follower
            if args.workout_url:
                sys.argv = ["workout_follower.py", args.workout_url]
            workout_follower.main()
        elif name == "avatar_sync":
            from scripts import avatar_sync
            avatar_sync.main()
        elif name == "engagement_sync":
            from scripts import engagement_sync
            engagement_sync.sync_engagement_now()
        elif name == "shapelist_sync":
            from scripts import shapelist_analyzer
            shapelist_analyzer.run(target_username=args.target or None)
    finally:
        sys.argv = saved_argv


def _run_chain(steps: list[str], args):
    from scripts.log_writer import write_crash_log
    for idx, step in enumerate(steps, 1):
        print(f"\n{'='*60}")
        print(f"  [ROTINA {idx}/{len(steps)}] Executando: {step}")
        print(f"{'='*60}")
        set_run_status(step, "running")
        try:
            _run_step(step, args)
        except KeyboardInterrupt:
            raise
        except BaseException as e:
            print(f"[!] Erro na etapa {step}: {e}")
            try:
                write_crash_log(step, f"Falha na rotina encadeada ({step})", str(e))
            except Exception:
                pass
        finally:
            set_run_status(step, "idle")


def main():
    parser = argparse.ArgumentParser(description="Hevy Agent Cloud Runner")
    parser.add_argument("script", choices=[
        "daily_sync",
        "hunter_combo",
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
        if args.script == "daily_sync":
            _run_chain(["self_healing", "engagement_sync", "avatar_sync"], args)
        elif args.script == "hunter_combo":
            _run_chain(["self_healing", "hunter_engine", "avatar_sync"], args)
        else:
            _run_step(args.script, args)
    finally:
        set_run_status(args.script, "idle")


if __name__ == "__main__":
    main()

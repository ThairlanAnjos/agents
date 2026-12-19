"""
engagement_sync.py — Analisa engajamento (curtidas, comentários, horários e dias da semana)
dos treinos do usuário logado no Hevy.

Salva o resultado agregado em data/engagement.json para exibição no gráfico da Overview.
"""
import json
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
import requests

sys.stdout.reconfigure(encoding="utf-8")

ROOT_DIR = Path(__file__).resolve().parent.parent
ENGAGEMENT_PATH = ROOT_DIR / "data" / "engagement.json"
API_BASE = "https://api.hevyapp.com"
BRT = timezone(timedelta(hours=-3))

HOUR_SLOTS = [
    ("05h–08h", 5, 8),
    ("08h–11h", 8, 11),
    ("11h–14h", 11, 14),
    ("14h–17h", 14, 17),
    ("17h–20h", 17, 20),
    ("20h–23h", 20, 23),
    ("23h–05h", 23, 29),
]

WEEKDAYS_PT = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]


def _parse_workout_dt(w: dict) -> datetime | None:
    created = w.get("created_at")
    if isinstance(created, str) and created:
        try:
            dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
            return dt.astimezone(BRT)
        except ValueError:
            pass
    ts = w.get("end_time") or w.get("start_time")
    if isinstance(ts, (int, float)) and ts > 0:
        return datetime.fromtimestamp(ts, tz=timezone.utc).astimezone(BRT)
    if isinstance(ts, str) and ts:
        try:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            return dt.astimezone(BRT)
        except ValueError:
            pass
    return None


def _get_slot_label(hour: int) -> str:
    for label, start_h, end_h in HOUR_SLOTS:
        if end_h <= 24:
            if start_h <= hour < end_h:
                return label
        else:
            if hour >= start_h or hour < (end_h - 24):
                return label
    return "23h–05h"


def fetch_all_workouts(username: str, token: str, max_pages: int = 80) -> list[dict]:
    headers = {
        "authorization": f"Bearer {token}",
        "x-api-key": "shelobs_hevy_web",
        "accept": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    }
    all_workouts: list[dict] = []
    offset = 0
    page_size = 5

    for _ in range(max_pages):
        url = f"{API_BASE}/user_workouts_paged?username={username}&limit={page_size}&offset={offset}"
        r = requests.get(url, headers=headers, timeout=12)
        if r.status_code != 200:
            break
        data = r.json()
        items = data if isinstance(data, list) else data.get("workouts", data.get("data", []))
        if not items:
            break
        all_workouts.extend(items)
        if len(items) < page_size:
            break
        offset += page_size

    return all_workouts


def aggregate_engagement(username: str, workouts: list[dict]) -> dict:
    hour_buckets = {
        label: {"label": label, "workouts": 0, "likes": 0, "comments": 0}
        for label, _, _ in HOUR_SLOTS
    }
    weekday_buckets = {
        idx: {"label": WEEKDAYS_PT[idx], "workouts": 0, "likes": 0, "comments": 0}
        for idx in range(7)
    }

    with_photo = {"workouts": 0, "likes": 0}
    without_photo = {"workouts": 0, "likes": 0}

    total_likes = 0
    total_comments = 0
    valid_count = 0

    for w in workouts:
        dt = _parse_workout_dt(w)
        if not dt:
            continue

        likes = int(w.get("like_count") or 0)
        comments = int(w.get("comment_count") or len(w.get("comments") or []))
        has_photo = bool(w.get("image_urls") or w.get("media"))

        valid_count += 1
        total_likes += likes
        total_comments += comments

        slot = _get_slot_label(dt.hour)
        hour_buckets[slot]["workouts"] += 1
        hour_buckets[slot]["likes"] += likes
        hour_buckets[slot]["comments"] += comments

        wd = dt.weekday()
        weekday_buckets[wd]["workouts"] += 1
        weekday_buckets[wd]["likes"] += likes
        weekday_buckets[wd]["comments"] += comments

        if has_photo:
            with_photo["workouts"] += 1
            with_photo["likes"] += likes
        else:
            without_photo["workouts"] += 1
            without_photo["likes"] += likes

    by_hour = []
    for label, _, _ in HOUR_SLOTS:
        b = hour_buckets[label]
        avg_likes = round(b["likes"] / b["workouts"], 1) if b["workouts"] > 0 else 0.0
        avg_comments = round(b["comments"] / b["workouts"], 2) if b["workouts"] > 0 else 0.0
        by_hour.append({
            "label": label,
            "workouts": b["workouts"],
            "likes": b["likes"],
            "comments": b["comments"],
            "avg_likes": avg_likes,
            "avg_comments": avg_comments,
        })

    by_weekday = []
    for idx in range(7):
        b = weekday_buckets[idx]
        avg_likes = round(b["likes"] / b["workouts"], 1) if b["workouts"] > 0 else 0.0
        avg_comments = round(b["comments"] / b["workouts"], 2) if b["workouts"] > 0 else 0.0
        by_weekday.append({
            "label": b["label"],
            "workouts": b["workouts"],
            "likes": b["likes"],
            "comments": b["comments"],
            "avg_likes": avg_likes,
            "avg_comments": avg_comments,
        })

    non_empty_hours = [h for h in by_hour if h["workouts"] > 0]
    non_empty_days = [d for d in by_weekday if d["workouts"] > 0]

    best_hour = max(non_empty_hours, key=lambda x: (x["avg_likes"], x["workouts"])) if non_empty_hours else None
    best_day = max(non_empty_days, key=lambda x: (x["avg_likes"], x["workouts"])) if non_empty_days else None

    return {
        "username": username,
        "synced_at": datetime.now(BRT).isoformat(),
        "total_workouts": valid_count,
        "total_likes": total_likes,
        "total_comments": total_comments,
        "avg_likes": round(total_likes / valid_count, 1) if valid_count > 0 else 0.0,
        "best_hour": best_hour,
        "best_day": best_day,
        "photo_vs_no_photo": {
            "with_photo_workouts": with_photo["workouts"],
            "with_photo_avg_likes": round(with_photo["likes"] / with_photo["workouts"], 1) if with_photo["workouts"] > 0 else 0.0,
            "without_photo_workouts": without_photo["workouts"],
            "without_photo_avg_likes": round(without_photo["likes"] / without_photo["workouts"], 1) if without_photo["workouts"] > 0 else 0.0,
        },
        "by_hour": by_hour,
        "by_weekday": by_weekday,
    }


def sync_engagement_now() -> dict:
    from scripts.browser_bridge import load_session, validate_token
    from scripts.log_writer import write_log

    session = load_session()
    if not session or not validate_token(session.get("token")):
        return {
            "ok": False,
            "error": "Sessão expirada ou ausente. Abra o hevy.com no Chrome com a extensão ativa e tente novamente.",
        }

    token = session["token"]
    username = session.get("username")
    if not username or username in ("current", "logado", "unknown"):
        r = requests.get(
            f"{API_BASE}/users/current",
            headers={"authorization": f"Bearer {token}", "x-api-key": "shelobs_hevy_web"},
            timeout=5,
        )
        if r.status_code == 200:
            data = r.json()
            if isinstance(data, list) and data:
                data = data[0]
            username = data.get("username")

    if not username:
        return {"ok": False, "error": "Usuário da sessão não identificado."}

    workouts = fetch_all_workouts(username, token)
    if not workouts:
        return {"ok": False, "error": "Nenhum treino retornado pela API do Hevy."}

    summary = aggregate_engagement(username, workouts)
    ENGAGEMENT_PATH.parent.mkdir(parents=True, exist_ok=True)
    from scripts.supabase_store import save_store
    save_store("engagement", ENGAGEMENT_PATH, summary)

    try:
        write_log(
            script="engagement_sync",
            stats={
                "treinos": summary["total_workouts"],
                "curtidas": summary["total_likes"],
                "comentarios": summary["total_comments"],
            },
            actions=[],
        )
    except Exception:
        pass

    return {"ok": True, "engagement": summary}


if __name__ == "__main__":
    res = sync_engagement_now()
    print(json.dumps({"ok": res.get("ok"), "error": res.get("error"), "total_workouts": (res.get("engagement") or {}).get("total_workouts")}, ensure_ascii=False))

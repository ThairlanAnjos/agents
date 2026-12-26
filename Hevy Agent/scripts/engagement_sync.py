"""
engagement_sync.py — Analisa engajamento (curtidas, comentários, evolução mensal, tendências 30d/90d,
horários e dias da semana) dos treinos do usuário logado no Hevy.

Salva o resultado agregado em data/engagement.json e na chave 'engagement' do Supabase (hevy_kv).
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
MONTHS_PT = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]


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


def _compute_window_trend(records: list[dict], now_dt: datetime, days: int) -> dict:
    curr_start = now_dt - timedelta(days=days)
    prev_start = now_dt - timedelta(days=days * 2)

    curr = [r for r in records if curr_start <= r["dt"] <= now_dt]
    prev = [r for r in records if prev_start <= r["dt"] < curr_start]

    curr_w = len(curr)
    curr_likes = sum(r["likes"] for r in curr)
    curr_comments = sum(r["comments"] for r in curr)
    curr_avg_likes = round(curr_likes / curr_w, 1) if curr_w > 0 else 0.0
    curr_avg_comments = round(curr_comments / curr_w, 2) if curr_w > 0 else 0.0

    prev_w = len(prev)
    prev_likes = sum(r["likes"] for r in prev)
    prev_comments = sum(r["comments"] for r in prev)
    prev_avg_likes = round(prev_likes / prev_w, 1) if prev_w > 0 else 0.0
    prev_avg_comments = round(prev_comments / prev_w, 2) if prev_w > 0 else 0.0

    likes_delta_pct = (
        round(((curr_avg_likes - prev_avg_likes) / prev_avg_likes) * 100, 1)
        if prev_avg_likes > 0 and curr_w > 0
        else None
    )
    comments_delta_pct = (
        round(((curr_avg_comments - prev_avg_comments) / prev_avg_comments) * 100, 1)
        if prev_avg_comments > 0 and curr_w > 0
        else None
    )

    return {
        "days": days,
        "workouts": curr_w,
        "likes": curr_likes,
        "comments": curr_comments,
        "avg_likes": curr_avg_likes,
        "avg_comments": curr_avg_comments,
        "prev_workouts": prev_w,
        "prev_avg_likes": prev_avg_likes,
        "prev_avg_comments": prev_avg_comments,
        "avg_likes_delta_pct": likes_delta_pct,
        "avg_comments_delta_pct": comments_delta_pct,
    }


def aggregate_engagement(username: str, workouts: list[dict]) -> dict:
    hour_buckets = {
        label: {"label": label, "workouts": 0, "likes": 0, "comments": 0}
        for label, _, _ in HOUR_SLOTS
    }
    weekday_buckets = {
        idx: {"label": WEEKDAYS_PT[idx], "workouts": 0, "likes": 0, "comments": 0}
        for idx in range(7)
    }
    month_buckets: dict[str, dict] = {}
    parsed_records: list[dict] = []

    with_photo = {"workouts": 0, "likes": 0, "comments": 0}
    without_photo = {"workouts": 0, "likes": 0, "comments": 0}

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

        parsed_records.append({
            "dt": dt,
            "likes": likes,
            "comments": comments,
            "has_photo": has_photo,
        })

        slot = _get_slot_label(dt.hour)
        hour_buckets[slot]["workouts"] += 1
        hour_buckets[slot]["likes"] += likes
        hour_buckets[slot]["comments"] += comments

        wd = dt.weekday()
        weekday_buckets[wd]["workouts"] += 1
        weekday_buckets[wd]["likes"] += likes
        weekday_buckets[wd]["comments"] += comments

        month_key = f"{dt.year:04d}-{dt.month:02d}"
        month_label = f"{MONTHS_PT[dt.month - 1]} {str(dt.year)[2:]}"
        if month_key not in month_buckets:
            month_buckets[month_key] = {
                "month_key": month_key,
                "label": month_label,
                "workouts": 0,
                "likes": 0,
                "comments": 0,
            }
        month_buckets[month_key]["workouts"] += 1
        month_buckets[month_key]["likes"] += likes
        month_buckets[month_key]["comments"] += comments

        if has_photo:
            with_photo["workouts"] += 1
            with_photo["likes"] += likes
            with_photo["comments"] += comments
        else:
            without_photo["workouts"] += 1
            without_photo["likes"] += likes
            without_photo["comments"] += comments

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

    by_month = []
    for m_key in sorted(month_buckets.keys()):
        b = month_buckets[m_key]
        avg_likes = round(b["likes"] / b["workouts"], 1) if b["workouts"] > 0 else 0.0
        avg_comments = round(b["comments"] / b["workouts"], 2) if b["workouts"] > 0 else 0.0
        by_month.append({
            "month_key": m_key,
            "label": b["label"],
            "workouts": b["workouts"],
            "likes": b["likes"],
            "comments": b["comments"],
            "avg_likes": avg_likes,
            "avg_comments": avg_comments,
        })

    now_dt = datetime.now(BRT)
    trends = {
        "d30": _compute_window_trend(parsed_records, now_dt, 30),
        "d90": _compute_window_trend(parsed_records, now_dt, 90),
    }

    non_empty_hours = [h for h in by_hour if h["workouts"] > 0]
    non_empty_days = [d for d in by_weekday if d["workouts"] > 0]
    non_empty_months = [m for m in by_month if m["workouts"] > 0]

    best_hour = max(non_empty_hours, key=lambda x: (x["avg_likes"], x["workouts"])) if non_empty_hours else None
    best_day = max(non_empty_days, key=lambda x: (x["avg_likes"], x["workouts"])) if non_empty_days else None
    best_month = max(non_empty_months, key=lambda x: (x["avg_likes"], x["workouts"])) if non_empty_months else None

    return {
        "username": username,
        "synced_at": now_dt.isoformat(),
        "total_workouts": valid_count,
        "total_likes": total_likes,
        "total_comments": total_comments,
        "avg_likes": round(total_likes / valid_count, 1) if valid_count > 0 else 0.0,
        "avg_comments": round(total_comments / valid_count, 2) if valid_count > 0 else 0.0,
        "best_hour": best_hour,
        "best_day": best_day,
        "best_month": best_month,
        "photo_vs_no_photo": {
            "with_photo_workouts": with_photo["workouts"],
            "with_photo_likes": with_photo["likes"],
            "with_photo_comments": with_photo["comments"],
            "with_photo_avg_likes": round(with_photo["likes"] / with_photo["workouts"], 1) if with_photo["workouts"] > 0 else 0.0,
            "with_photo_avg_comments": round(with_photo["comments"] / with_photo["workouts"], 2) if with_photo["workouts"] > 0 else 0.0,
            "without_photo_workouts": without_photo["workouts"],
            "without_photo_likes": without_photo["likes"],
            "without_photo_comments": without_photo["comments"],
            "without_photo_avg_likes": round(without_photo["likes"] / without_photo["workouts"], 1) if without_photo["workouts"] > 0 else 0.0,
            "without_photo_avg_comments": round(without_photo["comments"] / without_photo["workouts"], 2) if without_photo["workouts"] > 0 else 0.0,
        },
        "trends": trends,
        "by_month": by_month,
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
            f"{API_BASE}/account",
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

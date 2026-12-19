"""
Hevy Agent — Painel Web (Streamlit)
Execute com: .venv\\Scripts\\streamlit run dashboard.py
"""

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import streamlit as st
# PORT 7432 is standard for the unified API
SERVER_PORT = 7432


# ─── CONFIG ──────────────────────────────────────────────────────────────────

ROOT           = Path(__file__).parent.parent
WHITELIST_PATH = ROOT / "config" / "whitelist.json"
BLACKLIST_PATH = ROOT / "config" / "blacklist.json"
FROZEN_PATH    = ROOT / "data"   / "frozen_list.json"
hunterlist_PATH = ROOT / "config" / "hunterlist.json"
SETTINGS_PATH  = ROOT / "config" / "settings.json"
SESSION_PATH   = ROOT / "config" / "session.json"
LOGS_DIR       = ROOT / "logs"

st.set_page_config(
    page_title="Hevy Agent",
    page_icon="🏋️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://unpkg.com/@phosphor-icons/web@2.1.1/src/regular/style.css');
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

/* ── Reset & Base ──────────────────────────────────────────────────── */
html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    -webkit-font-smoothing: antialiased;
}
a { text-decoration: none !important; color: inherit; }

/* ── Layout: Streamlit overrides ───────────────────────────────────── */
.stMainBlockContainer { max-width: 960px; margin: 0 auto; padding-top: 2rem; }
h2 { font-size: 1.5rem !important; font-weight: 700 !important; letter-spacing: -0.02em; margin-bottom: 0.25rem !important; }
h3 { font-size: 1.1rem !important; font-weight: 600 !important; letter-spacing: -0.01em; }

/* ── Sidebar ───────────────────────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: #09090b;
    border-right: 1px solid #1e1e22;
}
[data-testid="stSidebar"] * { color: #a1a1aa !important; }
[data-testid="stSidebar"] h3 { color: #fafafa !important; }
[data-testid="stSidebar"] .stRadio label {
    font-size: 14px;
    font-weight: 500;
    padding: 8px 12px;
    border-radius: 8px;
    cursor: pointer;
    transition: all 0.15s ease;
    margin: 1px 0;
}
[data-testid="stSidebar"] .stRadio label:hover {
    background: rgba(255,255,255,0.06);
    color: #fafafa !important;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    font-size: 13px;
}
[data-testid="stSidebar"] hr {
    border-color: #1e1e22 !important;
    margin: 0.75rem 0 !important;
}

/* ── Metric Cards ──────────────────────────────────────────────────── */
[data-testid="metric-container"] {
    background: #fafafa;
    border: 1px solid #e4e4e7;
    border-radius: 12px;
    padding: 18px 20px;
    transition: border-color 0.2s ease;
}
[data-testid="metric-container"]:hover {
    border-color: #a1a1aa;
}
[data-testid="metric-container"] [data-testid="stMetricLabel"] {
    font-size: 12px !important;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: #71717a !important;
}
[data-testid="metric-container"] [data-testid="stMetricValue"] {
    font-size: 28px !important;
    font-weight: 700 !important;
    color: #18181b !important;
}

/* ── Buttons ───────────────────────────────────────────────────────── */
.stButton > button {
    border-radius: 8px;
    font-weight: 500;
    font-size: 13px;
    transition: all 0.15s ease;
    border: 1px solid #e4e4e7;
}
.stButton > button[kind="primary"] {
    background: #18181b;
    color: #fafafa;
    border: 1px solid #18181b;
    font-weight: 600;
    padding: 8px 20px;
}
.stButton > button[kind="primary"]:hover {
    background: #27272a;
    border-color: #27272a;
}
.stButton > button:not([kind="primary"]):hover {
    border-color: #a1a1aa;
    background: #fafafa;
}

/* ── Badges ────────────────────────────────────────────────────────── */
.badge {
    display: inline-flex;
    align-items: center;
    padding: 2px 10px;
    border-radius: 9999px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.02em;
    line-height: 1;
    height: 20px;
}
.badge-white  { background: #dbeafe; color: #1e40af; }
.badge-black  { background: #fee2e2; color: #991b1b; }
.badge-frozen { background: #e0f2fe; color: #0369a1; }
.badge-hunter { background: #fef3c7; color: #92400e; }

/* ── User Card (row component) ─────────────────────────────────────── */
.user-card {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 14px;
    border-radius: 10px;
    margin: 3px 0;
    background: #fafafa;
    border: 1px solid #e4e4e7;
    font-size: 13px;
    font-weight: 500;
    transition: border-color 0.15s ease, background 0.15s ease;
}
.user-card:hover {
    border-color: #a1a1aa;
    background: #f4f4f5;
}
.user-card img {
    border: 1px solid #e4e4e7;
}

/* ── Icon Link ─────────────────────────────────────────────────────── */
.icon-link {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 32px;
    height: 32px;
    border-radius: 8px;
    color: #71717a;
    transition: all 0.15s ease;
    text-decoration: none;
}
.icon-link:hover {
    color: #18181b;
    background: #f4f4f5;
}

/* ── Mini Progress Bar ─────────────────────────────────────────────── */
.mini-bar {
    display: inline-block;
    width: 56px;
    height: 5px;
    background: #e4e4e7;
    border-radius: 3px;
    overflow: hidden;
    vertical-align: middle;
}
.mini-bar-fill {
    height: 100%;
    border-radius: 3px;
    background: linear-gradient(90deg, #38bdf8, #0ea5e9);
    transition: width 0.3s ease;
}

/* ── Frozen Row ────────────────────────────────────────────────────── */
.frozen-row {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 10px 14px;
    border-radius: 10px;
    margin: 3px 0;
    background: #fafafa;
    border: 1px solid #e4e4e7;
    font-size: 13px;
    transition: border-color 0.15s ease;
}
.frozen-row:hover { border-color: #a1a1aa; }
.frozen-row .frozen-user {
    display: flex;
    align-items: center;
    gap: 8px;
    flex: 1;
    min-width: 0;
    font-weight: 500;
}
.frozen-row .frozen-user b {
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.frozen-row .frozen-meta {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 11px;
    color: #71717a;
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
}

/* ── Section Headers ───────────────────────────────────────────────── */
.section-label {
    font-size: 12px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #71717a;
    margin: 8px 0 6px;
    display: flex;
    align-items: center;
    gap: 6px;
}

/* ── Expander ──────────────────────────────────────────────────────── */
[data-testid="stExpander"] {
    border: 1px solid #e4e4e7 !important;
    border-radius: 10px !important;
}

/* ── Divider ───────────────────────────────────────────────────────── */
hr { border-color: #e4e4e7 !important; }

/* ── Alerts / Callouts ─────────────────────────────────────────────── */
[data-testid="stAlert"] {
    border-radius: 10px !important;
    font-size: 13px;
}

/* ── Dataframe ─────────────────────────────────────────────────────── */
[data-testid="stDataFrame"] {
    border: 1px solid #e4e4e7;
    border-radius: 10px;
    overflow: hidden;
}
</style>
""", unsafe_allow_html=True)


def ph(icon, size=16, color="currentColor"):
    """Renderiza um Phosphor icon usando CSS classes."""
    return f'<i class="ph ph-{icon}" style="font-size:{size}px; color:{color}; vertical-align:middle;"></i>'


def icon_link(username, icon="arrow-square-out", size=18):
    """Link externo pro perfil do Hevy com ícone Phosphor."""
    return (
        f'<a href="https://hevy.com/user/{username}" target="_blank" '
        f'class="icon-link" title="Abrir perfil de @{username}">'
        f'{ph(icon, size)}</a>'
    )


# ─── DATA HELPERS ─────────────────────────────────────────────────────────────

def load_json(path, default):
    p = Path(path)
    if p.exists():
        try:
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return default

def save_json(path, data):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def load_whitelist():
    raw = load_json(WHITELIST_PATH, {"whitelist": []}).get("whitelist", [])
    return sorted({(u if isinstance(u, str) else u.get("username", "")) for u in raw if u})

def save_whitelist(users):
    existing = load_json(WHITELIST_PATH, {})
    existing["whitelist"] = sorted(set(users))
    existing["updated_at"] = datetime.now().strftime("%Y-%m-%d")
    save_json(WHITELIST_PATH, existing)

def load_blacklist():
    return load_json(BLACKLIST_PATH, {"blacklist": []}).get("blacklist", [])

def save_blacklist(entries):
    existing = load_json(BLACKLIST_PATH, {})
    existing["blacklist"] = entries
    existing["updated_at"] = datetime.now().strftime("%Y-%m-%d")
    save_json(BLACKLIST_PATH, existing)

AVATARS_PATH = Path(ROOT) / "config" / "avatars.json"

def load_avatars():
    return load_json(AVATARS_PATH, {})

def get_avatar_url(username, avatars_dict):
    return avatars_dict.get(
        username,
        f"https://ui-avatars.com/api/?name={username}&background=random&color=fff&rounded=true&size=30"
    )

def load_frozen():
    return load_json(FROZEN_PATH, {})

def save_frozen(data):
    save_json(FROZEN_PATH, data)

def load_hunterlist():
    return load_json(hunterlist_PATH, {"hunterlist": []}).get("hunterlist", [])

def save_hunterlist(users):
    existing = load_json(hunterlist_PATH, {})
    existing["hunterlist"] = sorted(set(users))
    existing["updated_at"] = datetime.now().strftime("%Y-%m-%d")
    save_json(hunterlist_PATH, existing)

def load_settings():
    return load_json(SETTINGS_PATH, {"frozen_days": 90, "min_unfollow": 50, "max_unfollow": 60})

def load_session():
    return load_json(SESSION_PATH, {})

def frozen_days_left(ts, frozen_days):
    try:
        expires = datetime.fromisoformat(ts) + timedelta(days=frozen_days)
        remaining = (expires - datetime.now()).days
        return max(0, remaining)
    except Exception:
        return 0


# ─── PÁGINAS ─────────────────────────────────────────────────────────────────

def page_dashboard():
    col_title, col_btn = st.columns([4, 1], vertical_alignment="center")
    col_title.markdown(f"<h2>{ph('barbell', 32, '#3b82f6')} Hevy Agent</h2>", unsafe_allow_html=True)
    
    # Adiciona um pequeno espaço para alinhar com o título
    col_btn.markdown("<div style='margin-top: 5px;'></div>", unsafe_allow_html=True)
    
    # Botão de Refresh (Auto-Cura) no topo
    if col_btn.button("🔄 Refresh", type="primary", key="run_self_healing_dash", use_container_width=True):
        st.info("Atualizando dados e filtrando intrusos...")
        output_box = st.empty()
        full_output = ""
        try:
            env = os.environ.copy()
            proc = subprocess.Popen(
                [sys.executable, "-m", "scripts.self_healing"],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.PIPE,
                text=True, cwd=str(ROOT), encoding="utf-8", errors="replace", env=env,
            )
            for line in proc.stdout:
                full_output += line
                output_box.code(full_output, language="text")
            proc.wait()
            if proc.returncode == 0:
                st.success("Refresh finalizado com sucesso!")
            else:
                st.error(f"Erro: Código {proc.returncode}")
        except Exception as e:
            st.error(f"Erro Fatal: {e}")

    # ─── CALLOUT DO DIA ──────────────────────────────────────────────────────
    weekday = datetime.now().weekday()  # 0=seg, 1=ter, ..., 5=sab, 6=dom
    days_pt = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
    day_name = days_pt[weekday]

    if weekday <= 4:  # Seg-Sex
        st.info(
            f"📅 **{day_name}** — Dia de **seguir e interagir**. "
            "Curta treinos, comente, siga perfis novos da hunterlist."
        )
    elif weekday == 5:  # Sábado
        st.warning(
            f"📅 **{day_name}** — Dia de **pausa total**. "
            "Relaxe, sem ações automatizadas. Deixe o algoritmo respirar. 🧘"
        )
    else:  # Domingo
        st.error(
            f"📅 **{day_name}** — Dia de **unfollow em massa**. "
            "Dispare a Metralhadora para limpar quem não segue de volta. 🎯"
        )

    session = load_session()
    user_piscado = session.get("username")
    if user_piscado:
        st.success(f"Pescador: Conectado como **@{user_piscado}**", icon="🎣")
    else:
        st.warning("Aguardando identificação... Abra o Hevy.com no Chrome com a extensão ativa.", icon="⏳")

    st.divider()

    whitelist = load_whitelist()
    blacklist = load_blacklist()
    frozen    = load_frozen()
    hunterlist = load_hunterlist()
    settings  = load_settings()
    frozen_days = settings.get("frozen_days", 90)

    active_frozen = sum(1 for ts in frozen.values() if frozen_days_left(ts, frozen_days) > 0)

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Whitelist", len(whitelist), help="Usuários intocáveis")
    c2.metric("Blacklist", len(blacklist), help="Banidos permanentes")
    c3.metric("Frozen (ativos)", active_frozen, help=f"Congelados por {frozen_days} dias")
    c4.metric("Frozen (total)", len(frozen))
    c5.metric("Hunterlist", len(hunterlist), help="Monitorados de perto")

    st.divider()
    st.subheader("Visão rápida")

    avatars = load_avatars()

    col_w, col_b = st.columns(2)
    with col_w:
        st.markdown(f'<div class="section-label">{ph("shield-check", 14, "#3b82f6")} Whitelist</div>', unsafe_allow_html=True)
        for u in whitelist[-6:]:
            img = get_avatar_url(u, avatars)
            st.markdown(
                f'<div class="user-card">'
                f'<div style="display:flex;align-items:center;gap:8px;"><img src="{img}" style="width:24px;height:24px;border-radius:50%;"><span>@{u}</span></div>'
                f'<div style="display:flex;align-items:center;gap:8px;">{icon_link(u)}'
                f'<span class="badge badge-white">white</span></div></div>',
                unsafe_allow_html=True,
            )

    with col_b:
        st.markdown(f'<div class="section-label">{ph("prohibit", 14, "#ef4444")} Blacklist</div>', unsafe_allow_html=True)
        entries = blacklist[-6:]
        for e in entries:
            username = e.get("username", e) if isinstance(e, dict) else e
            reason   = e.get("reason", "") if isinstance(e, dict) else ""
            img = get_avatar_url(username, avatars)
            st.markdown(
                f'<div class="user-card">'
                f'<div style="display:flex;align-items:center;gap:8px;"><img src="{img}" style="width:24px;height:24px;border-radius:50%;"><span>@{username}</span></div>'
                f'<div style="display:flex;align-items:center;gap:8px;">{icon_link(username)}'
                f'<span class="badge badge-black" title="{reason}">black</span></div></div>',
                unsafe_allow_html=True,
            )

    if hunterlist:
        st.divider()
        st.markdown(f'<div class="section-label">{ph("crosshair-simple", 14, "#d97706")} Hunterlist</div>', unsafe_allow_html=True)
        cols = st.columns(2)
        for i, u in enumerate(hunterlist[-6:]):
            img = get_avatar_url(u, avatars)
            cols[i % 2].markdown(
                f'<div class="user-card">'
                f'<div style="display:flex;align-items:center;gap:8px;"><img src="{img}" style="width:24px;height:24px;border-radius:50%;"><span>@{u}</span></div>'
                f'<div style="display:flex;align-items:center;gap:8px;">{icon_link(u)}'
                f'<span class="badge badge-hunter">hunter</span></div></div>',
                unsafe_allow_html=True,
            )

    st.divider()
    with st.expander("📸 Sincronizar Fotinhas Retroativas", expanded=False):
        st.caption("Baixa as fotos reias pelo Chrome, de 10 em 10 perfis já salvos para evitar Rate Limit e proteger sua conta do Hevy.")
        if st.button("🏋️‍♀️ Buscar 10 perfis no Chrome", key="run_avatar_sync", type="primary"):
            st.info("Iniciando sincronização (aprox 30 segundos)...")
            output_box = st.empty()
            full_out = ""
            try:
                env = os.environ.copy()
                proc = subprocess.Popen(
                    [sys.executable, "-m", "scripts.avatar_sync"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    stdin=subprocess.PIPE,
                    text=True,
                    cwd=str(ROOT),
                    encoding="utf-8",
                    errors="replace",
                    env=env,
                )
                for line in proc.stdout:
                    full_out += line
                    output_box.code(full_out, language="text")
                proc.wait()
                if proc.returncode == 0:
                    st.success("Busca finalizada! As fotinhas vão atualizar assim que a página recarregar.")
                    time.sleep(2)
                    st.rerun()
                else:
                    st.error(f"Erro no processo ({proc.returncode})")
            except Exception as e:
                st.error(f"Erro fatal: {e}")

def page_whitelist():
    st.markdown(f"<h2>{ph('shield-check', 32, '#3b82f6')} Whitelist</h2>", unsafe_allow_html=True)
    st.caption("Usuários que nunca serão removidos")
    st.divider()

    whitelist = load_whitelist()
    avatars = load_avatars()

    # Adicionar
    with st.expander("➕ Adicionar usuário", expanded=False):
        new_user = st.text_input("Username (sem @)", key="wl_add_input").strip().lower()
        if st.button("Adicionar", type="primary", key="wl_add_btn"):
            if new_user and new_user not in whitelist:
                whitelist.append(new_user)
                save_whitelist(whitelist)
                # Whitelist → Hunterlist automático
                hunterlist = load_hunterlist()
                if new_user not in hunterlist:
                    hunterlist.append(new_user)
                    save_hunterlist(hunterlist)
                st.success(f"@{new_user} adicionado à Whitelist e Hunterlist!")
                st.rerun()
            elif new_user in whitelist:
                st.warning(f"@{new_user} já está na lista.")

    search_query = st.text_input("🔍 Pesquisar na Whitelist", placeholder="Digite o @ ou nome...", key="wl_search").strip().lower()
    
    filtered_whitelist = [u for u in whitelist if search_query in u.lower()] if search_query else whitelist

    st.markdown(f"**{len(filtered_whitelist)} usuários encontrados (Total: {len(whitelist)})**")
    st.divider()

    # Listagem com remoção
    for u in filtered_whitelist:
        img = get_avatar_url(u, avatars)
        c1, c2 = st.columns([8, 1])
        c1.markdown(
            f'<div class="user-card">'
            f'<div style="display:flex;align-items:center;gap:10px;">'
            f'<img src="{img}" style="width:28px;height:28px;border-radius:50%;">'
            f'<b>@{u}</b></div>'
            f'{icon_link(u)}</div>',
            unsafe_allow_html=True
        )
        if c2.button("🗑️", key=f"wl_del_{u}", help=f"Remover @{u}"):
            whitelist.remove(u)
            save_whitelist(whitelist)
            st.rerun()


def page_blacklist():
    st.markdown(f"<h2>{ph('prohibit', 32, '#ef4444')} Blacklist</h2>", unsafe_allow_html=True)
    st.caption("Usuários banidos permanentemente")
    st.divider()

    blacklist = load_blacklist()
    avatars = load_avatars()
    today = datetime.now().strftime("%Y-%m-%d")

    # Adicionar
    with st.expander("➕ Adicionar usuário", expanded=False):
        col1, col2 = st.columns([2, 3])
        new_user   = col1.text_input("Username (sem @)", key="bl_add_user").strip().lower()
        new_reason = col2.text_input("Motivo", key="bl_add_reason").strip()
        if st.button("Adicionar", type="primary", key="bl_add_btn"):
            existing_usernames = [
                (e.get("username") if isinstance(e, dict) else e) for e in blacklist
            ]
            if new_user and new_user not in existing_usernames:
                blacklist.append({
                    "username":     new_user,
                    "reason":       new_reason or "Adicionado via dashboard",
                    "date_added":   today,
                    "last_checked": today,
                    "url":          f"https://hevy.com/user/{new_user}",
                })
                save_blacklist(blacklist)
                
                # Check and remove from frozen list
                frozen = load_frozen()
                if new_user in frozen:
                    del frozen[new_user]
                    save_frozen(frozen)
                
                # Check and remove from hunterlist just in case
                hunterlist = load_hunterlist()
                if new_user in hunterlist:
                    hunterlist.remove(new_user)
                    save_hunterlist(hunterlist)
                    
                st.success(f"@{new_user} banido! (Removido de outras listas se necessário)")
                st.rerun()
            elif new_user in existing_usernames:
                st.warning(f"@{new_user} já está na blacklist.")

    c_search, c_filter = st.columns([2, 1])
    search_query = c_search.text_input("🔍 Pesquisar na Blacklist", placeholder="Digite o @ ou nome...", key="bl_search").strip().lower()
    period_filter = c_filter.selectbox("📅 Adicionado em", ["Todos os tempos", "Últimos 7 dias", "Últimos 30 dias", "Este mês"])
    
    filtered_blacklist = []
    now = datetime.now()
    
    for e in blacklist:
        username = (e.get("username", e) if isinstance(e, dict) else e).lower()
        if search_query and search_query not in username:
            continue
            
        if period_filter != "Todos os tempos":
            date_str = e.get("date_added", "") if isinstance(e, dict) else ""
            if not date_str: continue
            try:
                dt = datetime.strptime(date_str, "%Y-%m-%d")
                days_diff = (now - dt).days
                if period_filter == "Últimos 7 dias" and days_diff > 7: continue
                if period_filter == "Últimos 30 dias" and days_diff > 30: continue
                if period_filter == "Este mês" and (dt.month != now.month or dt.year != now.year): continue
            except:
                continue
                
        filtered_blacklist.append(e)

    st.markdown(f"**{len(filtered_blacklist)} usuários encontrados (Total: {len(blacklist)})**")
    st.divider()

    for entry in filtered_blacklist:
        username = entry.get("username", entry) if isinstance(entry, dict) else entry
        reason   = entry.get("reason", "—")   if isinstance(entry, dict) else "—"
        date     = entry.get("date_added", "—") if isinstance(entry, dict) else "—"
        img = get_avatar_url(username, avatars)

        c1, c2 = st.columns([8, 1])
        c1.markdown(
            f'<div class="user-card">'
            f'<div style="display:flex;align-items:center;gap:10px;">'
            f'<img src="{img}" style="width:28px;height:28px;border-radius:50%;">'
            f'<div><b>@{username}</b>'
            f'<div style="font-size:11px;color:#71717a;margin-top:1px;">{reason} · {date}</div>'
            f'</div></div>'
            f'<div style="display:flex;align-items:center;gap:8px;">'
            f'{icon_link(username)}'
            f'<span class="badge badge-black">black</span></div></div>',
            unsafe_allow_html=True
        )
        if c2.button("🗑️", key=f"bl_del_{username}", help=f"Remover @{username}"):
            blacklist = [e for e in blacklist if (e.get("username") if isinstance(e, dict) else e) != username]
            save_blacklist(blacklist)
            st.rerun()


def page_frozen():
    st.markdown(f"<h2>{ph('snowflake', 32, '#0ea5e9')} Frozen List</h2>", unsafe_allow_html=True)
    st.caption("Usuários temporariamente congelados")
    st.divider()

    frozen   = load_frozen()
    avatars  = load_avatars()
    settings = load_settings()
    frozen_days = settings.get("frozen_days", 90)

    if not frozen:
        st.info("Nenhum usuário congelado no momento.")
        return

    active   = {u: ts for u, ts in frozen.items() if frozen_days_left(ts, frozen_days) > 0}
    expired  = {u: ts for u, ts in frozen.items() if frozen_days_left(ts, frozen_days) == 0}

    c_search, c_filter = st.columns([2, 1])
    search_query = c_search.text_input("🔍 Pesquisar na Frozen List", placeholder="Digite o @ ou nome...", key="fr_search").strip().lower()
    period_filter = c_filter.selectbox("📅 Congelado em", ["Todos os tempos", "Últimos 7 dias", "Últimos 30 dias", "Este mês"])
    
    filtered_active = {}
    now = datetime.now()
    
    for u, ts in active.items():
        if search_query and search_query not in u.lower():
            continue
            
        if period_filter != "Todos os tempos":
            try:
                dt = datetime.fromisoformat(ts)
                days_diff = (now - dt).days
                if period_filter == "Últimos 7 dias" and days_diff > 7: continue
                if period_filter == "Últimos 30 dias" and days_diff > 30: continue
                if period_filter == "Este mês" and (dt.month != now.month or dt.year != now.year): continue
            except:
                continue
                
        filtered_active[u] = ts

    st.markdown(f"**{len(active)} ativos** · {len(expired)} expirados")

    if expired:
        if st.button("🧹 Limpar expirados", key="frozen_clean"):
            save_frozen(active)
            st.success(f"{len(expired)} entradas expiradas removidas.")
            st.rerun()

    st.divider()

    if not filtered_active:
        st.info("Nenhum usuário encontrado na busca.")
        return

    for username, ts in sorted(filtered_active.items(), key=lambda x: x[1], reverse=True):
        days_left  = frozen_days_left(ts, frozen_days)
        frozen_on  = datetime.fromisoformat(ts).strftime("%d/%m")
        pct        = int((1 - days_left / frozen_days) * 100)
        img = get_avatar_url(username, avatars)

        col_card, col_link, col_btn = st.columns([6, 1, 1])
        col_card.markdown(
            f'<div class="frozen-row">'
            f'<div class="frozen-user">'
            f'<img src="{img}" style="width:26px;height:26px;border-radius:50%;">'
            f'<b>@{username}</b></div>'
            f'<div class="frozen-meta">'
            f'{ph("calendar-blank", 13, "#94a3b8")} {frozen_on}'
            f'&nbsp;&nbsp;'
            f'<div class="mini-bar"><div class="mini-bar-fill" style="width:{pct}%"></div></div>'
            f'&nbsp;{days_left}d'
            f'</div></div>',
            unsafe_allow_html=True
        )
        col_link.markdown(icon_link(username, "arrow-square-out", 20), unsafe_allow_html=True)
        if col_btn.button("🔓", key=f"fr_del_{username}", help="Descongelar"):
            del frozen[username]
            save_frozen(frozen)
            st.rerun()


def page_hunterlist():
    st.markdown(f"<h2>{ph('crosshair-simple', 32, '#d97706')} Hunterlist</h2>", unsafe_allow_html=True)
    st.caption("Usuários monitorados de perto — base para interações futuras")
    st.divider()

    hunterlist = load_hunterlist()
    avatars = load_avatars()

    with st.expander("➕ Adicionar usuário", expanded=False):
        new_user = st.text_input("Username (sem @)", key="hl_add_input").strip().lower()
        if st.button("Adicionar", type="primary", key="hl_add_btn"):
            if new_user and new_user not in hunterlist:
                hunterlist.append(new_user)
                save_hunterlist(hunterlist)
                st.success(f"@{new_user} adicionado à hunterlist!")
                st.rerun()
            elif new_user in hunterlist:
                st.warning(f"@{new_user} já está na hunterlist.")

    search_query = st.text_input("🔍 Pesquisar na Hunterlist", placeholder="Digite o @ ou nome...", key="hl_search").strip().lower()
    
    filtered_hunterlist = [u for u in hunterlist if search_query in u.lower()] if search_query else hunterlist

    st.markdown(f"**{len(filtered_hunterlist)} usuários encontrados (Total: {len(hunterlist)})**")
    st.divider()

    if not filtered_hunterlist:
        st.info("Nenhum usuário encontrado.")
        return

    for u in sorted(filtered_hunterlist):
        img = get_avatar_url(u, avatars)
        c1, c2 = st.columns([8, 1])
        c1.markdown(
            f'<div class="user-card">'
            f'<div style="display:flex;align-items:center;gap:10px;">'
            f'<img src="{img}" style="width:28px;height:28px;border-radius:50%;">'
            f'<b>@{u}</b></div>'
            f'{icon_link(u)}</div>',
            unsafe_allow_html=True
        )
        if c2.button("🗑️", key=f"hl_del_{u}", help=f"Remover @{u}"):
            hunterlist.remove(u)
            save_hunterlist(hunterlist)
            st.rerun()

    st.divider()
    with st.expander("⚡ Hunter Engine — Interagir com treinos", expanded=False):
        st.caption(
            "Curte e comenta o último treino de cada perfil da Hunterlist. "
            "Comentários contextuais alternados automaticamente. "
            "Delay de 5-12s entre perfis para parecer humano."
        )
        if st.button("Disparar Hunter Engine", type="primary", key="run_hunter_engine"):
            st.info("Iniciando Hunter Engine...")
            output_box = st.empty()
            full_out = ""
            try:
                env = os.environ.copy()
                proc = subprocess.Popen(
                    [sys.executable, "-m", "scripts.hunter_engine"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    stdin=subprocess.PIPE,
                    text=True,
                    cwd=str(ROOT),
                    encoding="utf-8",
                    errors="replace",
                    env=env,
                )
                for line in proc.stdout:
                    full_out += line
                    output_box.code(full_out, language="text")
                proc.wait()
                if proc.returncode == 0:
                    st.success("Hunter Engine finalizada!")
                    # Ler history.json para mostrar um resumo
                    try:
                        history_path = LOGS_DIR / "history.json"
                        if history_path.exists():
                            data = json.loads(history_path.read_text(encoding="utf-8"))
                            executions = data.get("executions", [])
                            if executions:
                                last_exec = executions[-1]
                                if last_exec.get("script") == "hunter_engine":
                                    stats = last_exec.get("stats", {})
                                    st.info(
                                        f"📊 **Resumo:** {stats.get('hunters_analyzed', 0)} analisados | "
                                        f"👍 {stats.get('liked', 0)} likes | "
                                        f"💬 {stats.get('commented', 0)} comentários | "
                                        f"⏭️ {stats.get('already_interacted', 0) + stats.get('skipped_api_check', 0)} pulados"
                                    )
                                    
                                    actions = last_exec.get("actions", [])
                                    interacted = [a for a in actions if a.get("action") in ("LIKE", "COMMENT", "LIKE & COMMENT")]
                                    if interacted:
                                        st.write("**Interações realizadas:**")
                                        for a in interacted:
                                            st.write(f"- **@{a['user']}**: {a['action']} {a.get('detail', '')}")
                    except Exception as ex:
                        st.warning(f"Não foi possível carregar o resumo: {ex}")
                    
                    if st.button("Recarregar Página"):
                        st.rerun()
                else:
                    st.error(f"Erro no processo ({proc.returncode})")
            except Exception as e:
                st.error(f"Erro fatal: {e}")


def page_metralhadora():
    st.markdown(f"<h2>{ph('crosshair', 32, '#ef4444')} Metralhadora</h2>", unsafe_allow_html=True)
    st.caption("Unfollow automático de quem não segue de volta")
    st.divider()

    settings = load_settings()
    col1, col2 = st.columns(2)
    min_un = col1.number_input("Mín. unfollows", value=settings.get("min_unfollow", 50), min_value=1, max_value=500)
    max_un = col2.number_input("Máx. unfollows", value=settings.get("max_unfollow", 60), min_value=1, max_value=500)

    if st.button("⚠️ Salvar configurações", key="save_settings"):
        settings["min_unfollow"] = int(min_un)
        settings["max_unfollow"] = int(max_un)
        save_json(SETTINGS_PATH, settings)
        st.success("Configurações salvas!")

    st.divider()
    st.warning("Isso vai executar unfollows reais. Use com cuidado.")

    if st.button("🚀 Disparar Metralhadora", type="primary", key="run_metralhadora"):
        st.info("Iniciando... isso pode levar alguns minutos.")
        output_box = st.empty()
        full_output = ""

        try:
            env = os.environ.copy()
            proc = subprocess.Popen(
                [sys.executable, "-m", "scripts.followers_manager"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                stdin=subprocess.PIPE,
                text=True,
                cwd=str(ROOT),
                encoding="utf-8",
                errors="replace",
                env=env,
            )
            for line in proc.stdout:
                full_output += line
                output_box.code(full_output, language="text")
            proc.wait()
            if proc.returncode == 0:
                st.success("Concluído!")
            else:
                st.error(f"Processo encerrou com código {proc.returncode}")
        except Exception as e:
            st.error(f"Erro: {e}")


def page_profile_follower():
    st.markdown(f"<h2>{ph('users-three', 32, '#8b5cf6')} Clonador de Perfil</h2>", unsafe_allow_html=True)
    st.caption("Siga automaticamente os seguidores de um perfil famoso/alvo (ex: cbum).")
    st.divider()

    st.info("Esta ferramenta fará seu perfil seguir pessoas reais, aplicando automaticamente as regras de Blacklist e Frozen List.")
    
    col1, col2 = st.columns(2)
    target_profile = col1.text_input("Perfil Alvo (sem @)", placeholder="Ex: cbum").strip().replace("@", "")
    max_follows = col2.number_input("Máximo de pessoas para seguir", min_value=1, max_value=2000, value=100)
    
    if st.button("🚀 Disparar Clonador", type="primary", key="run_profile_follower"):
        if not target_profile:
            st.warning("Por favor, digite o nome de um perfil alvo.")
            return
            
        st.info(f"Iniciando raspagem e follows em seguidores de @{target_profile}...")
        output_box = st.empty()
        full_output = ""

        try:
            env = os.environ.copy()
            proc = subprocess.Popen(
                [sys.executable, "-m", "scripts.profile_follower", target_profile, str(int(max_follows))],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                stdin=subprocess.PIPE,
                text=True,
                cwd=str(ROOT),
                encoding="utf-8",
                errors="replace",
                env=env,
            )
            for line in proc.stdout:
                full_output += line
                output_box.code(full_output, language="text")
            proc.wait()
            
            if proc.returncode == 0:
                st.success("Concluído!")
            else:
                st.error(f"Processo encerrou com código {proc.returncode}")
        except Exception as e:
            st.error(f"Erro: {e}")

def page_logs():
    import pandas as pd

    HISTORY_FILE = LOGS_DIR / "history.json"

    SCRIPT_LABELS = {
        "metralhadora":     "🎯 Smart Clean (Unfollow)",
        "workout_follower": "🏋️ Extrator de Treinos",
        "hunter_engine":    "🤖 Hunter Engine (Interações)",
        "profile_follower": "👥 Clonador de Perfil",
    }
    SCRIPT_COLORS = {
        "metralhadora":     "#fee2e2",
        "workout_follower": "#dbeafe",
        "hunter_engine":    "#fef3c7",
        "profile_follower": "#e0e7ff",
    }
    
    def get_label(script_name):
        if script_name in SCRIPT_LABELS:
            return SCRIPT_LABELS[script_name]
        if script_name.startswith("followers_of_"):
            return f"👥 Clonador de Perfil ({script_name.replace('followers_of_', '@')})"
        return script_name.capitalize()

    def get_color(script_name):
        return SCRIPT_COLORS.get(script_name, "#f3f4f6")
    PERIODS = {
        "Últimos 7 dias":   7,
        "Últimos 30 dias":  30,
        "Últimos 3 meses":  90,
        "Último ano":       365,
        "Tudo":             None,
    }

    st.markdown(f"<h2>{ph('list-magnifying-glass', 32, '#10b981')} Logs Realtime</h2>", unsafe_allow_html=True)
    st.caption("Acompanhe o que o Hevy Agent está fazendo agora")
    st.divider()

    # ── Carrega history.json ──────────────────────────────────────────────────
    if not HISTORY_FILE.exists():
        st.info("Nenhum log registrado ainda. Execute a Metralhadora ou Follow por Treino para começar.")
        return

    try:
        all_executions = json.loads(HISTORY_FILE.read_text(encoding="utf-8")).get("executions", [])
    except Exception as e:
        st.error(f"Erro ao ler history.json: {e}")
        return

    if not all_executions:
        st.info("Histórico vazio.")
        return

    # ── Filtros ───────────────────────────────────────────────────────────────
    col_period, col_script = st.columns([2, 2])

    period_label  = col_period.selectbox("Período", list(PERIODS.keys()))
    scripts_found = sorted({get_label(e.get("script", "")) for e in all_executions if e.get("script")})
    script_filter = col_script.selectbox(
        "Script",
        ["Todos"] + scripts_found,
        key="log_script_filter",
    )

    # Aplica filtro de período
    days = PERIODS[period_label]
    now  = datetime.now()
    executions = []
    for e in all_executions:
        try:
            ts = datetime.fromisoformat(e.get("timestamp", ""))
            if days is None or (now - ts).days <= days:
                executions.append(e)
        except Exception:
            continue

    # Aplica filtro de script
    if script_filter != "Todos":
        executions = [e for e in executions if get_label(e.get("script")) == script_filter]

    executions = sorted(executions, key=lambda e: e.get("timestamp", ""), reverse=True)

    if not executions:
        st.info("Nenhuma execução encontrada para o período/filtro selecionado.")
        return

    # ── Tabela resumo ─────────────────────────────────────────────────────────
    st.markdown(f"**{len(executions)} execuções** no período selecionado")

    rows = []
    for e in executions:
        stats = e.get("stats", {})
        ts    = e.get("timestamp", "")
        try:
            ts_fmt = datetime.fromisoformat(ts).strftime("%d/%m/%Y %H:%M")
        except Exception:
            ts_fmt = ts
        rows.append({
            "Data/Hora": ts_fmt,
            "Script":    get_label(e.get("script", "—")),
            "Ações":     len(e.get("actions", [])),
            **{k.replace("_", " ").title(): v
               for k, v in stats.items() if k != "workout_url"},
            "_id": e.get("id"),
        })

    df_resumo = pd.DataFrame(rows)
    st.dataframe(
        df_resumo.drop(columns=["_id"], errors="ignore"),
        use_container_width=True,
        hide_index=True,
    )

    st.divider()

    # ── Detalhe de uma execução ───────────────────────────────────────────────
    st.subheader("Detalhe")
    options     = [f"{r['Data/Hora']} — {r['Script']}" for r in rows]
    selected_i  = st.selectbox("Selecione uma execução", range(len(options)),
                               format_func=lambda i: options[i])
    entry       = executions[selected_i]
    script      = entry.get("script", "")
    stats       = entry.get("stats", {})
    actions     = entry.get("actions", [])

    color = get_color(script)
    label = get_label(script)
    st.markdown(
        f'<div style="background:{color};padding:12px 16px;border-radius:10px;'
        f'font-weight:600;font-size:15px;color:black;">{label} &mdash; {entry.get("id","")}</div>',
        unsafe_allow_html=True,
    )
    st.write("")

    # Cards de métricas
    stat_items = [(k, v) for k, v in stats.items() if k != "workout_url"]
    if stat_items:
        cols = st.columns(min(len(stat_items), 5))
        for i, (k, v) in enumerate(stat_items):
            cols[i % len(cols)].metric(k.replace("_", " ").title(), v)

    if stats.get("workout_url"):
        st.caption(f"Treino: [{stats['workout_url']}]({stats['workout_url']})")

    st.write("")

    # Tabela de ações com filtro de status
    if actions:
        st.markdown(f"**{len(actions)} ações registradas**")
        statuses      = sorted({a.get("status", "") for a in actions})
        filter_status = st.multiselect("Filtrar por status", statuses,
                                       default=statuses, key="log_status_filter")
        filtered = [a for a in actions if a.get("status") in filter_status]

        df = pd.DataFrame(filtered).rename(columns={
            "user":   "Usuário",
            "action": "Ação",
            "status": "Status",
            "time":   "Horário",
        })
        if "Usuário" in df.columns:
            df["Perfil"] = df["Usuário"].apply(lambda u: f"https://hevy.com/user/{u}")

        st.dataframe(df, use_container_width=True, hide_index=True)
        st.info("Nenhuma ação registrada nesta execução.")


def page_following():
    st.markdown(f"<h2>{ph('users', 32, '#8b5cf6')} Pessoas que Sigo</h2>", unsafe_allow_html=True)
    st.caption("Lista de perfis que você segue atualmente (sincronizada no último disparo)")
    st.divider()

    following_path = ROOT / "data" / "last_following.json"
    following = load_json(following_path, [])
    avatars = load_avatars()

    if not following:
        st.info("Lista de seguindo está vazia ou ainda não foi sincronizada. Rode a Metralhadora ou o Auto-Cura para atualizar.")
        return

    c_search, c_order = st.columns([2, 1])
    search_query = c_search.text_input("🔍 Pesquisar na lista", placeholder="Digite o @ ou nome...", key="follow_search").strip().lower()
    order_filter = c_order.selectbox("↕️ Ordenar por", ["Últimos seguidos", "Ordem Alfabética"])
    
    if search_query:
        following = [u for u in following if search_query in u.lower()]

    st.markdown(f"**{len(following)} usuários encontrados**")
    st.divider()

    # Create columns for grid layout
    cols = st.columns(3)
    
    display_list = sorted(following) if order_filter == "Ordem Alfabética" else following
    
    for i, u in enumerate(display_list):
        img = get_avatar_url(u, avatars)
        cols[i % 3].markdown(
            f'<div class="user-card">'
            f'<div style="display:flex;align-items:center;gap:10px;">'
            f'<img src="{img}" style="width:28px;height:28px;border-radius:50%;">'
            f'<b>@{u}</b></div>'
            f'{icon_link(u)}</div>',
            unsafe_allow_html=True
        )


# ─── NAV RENDER ──────────────────────────────────────────────────────────────

PAGES = {
    "Dashboard":    page_dashboard,
    "Seguindo":     page_following,
    "Whitelist":    page_whitelist,
    "Blacklist":    page_blacklist,
    "Frozen":       page_frozen,
    "Hunterlist":   page_hunterlist,
    "Clonador":     page_profile_follower,
    "Metralhadora": page_metralhadora,
    "Logs":         page_logs,
}

with st.sidebar:
    st.markdown(f"<h3>{ph('barbell', 24, '#3b82f6')} Hevy Agent</h3>", unsafe_allow_html=True)
    
    # Exibe usuário pescado se houver
    session = load_session()
    user_piscado = session.get("username")
    if user_piscado:
        st.markdown(f"👤 **@{user_piscado}**")
        
    st.markdown("---")
    choice = st.radio("", list(PAGES.keys()), label_visibility="collapsed")
    st.markdown("---")
    st.caption(f"{ph('check-circle', 14, '#10b981')} Servidor ativo · porta {SERVER_PORT}", unsafe_allow_html=True)
    st.caption("v3.0 · Streamlit")

if choice in PAGES:
    PAGES[choice]()

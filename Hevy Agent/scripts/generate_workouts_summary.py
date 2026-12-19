import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKOUTS_PATH = ROOT / "output" / "thairlananjos_treinos_ano_2026.json"
ROUTINES_PATH = ROOT / "data" / "routines_dump.json"
ROUTINES_ALL_PATH = ROOT / "data" / "routines_dump_all.json"
OUTPUT_MD = ROOT / "meus_treinos_A_e_B.md"

def load_json(p):
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return None
    return None

workouts = load_json(WORKOUTS_PATH) or []
routines_data = load_json(ROUTINES_PATH) or {}
routines_all = load_json(ROUTINES_ALL_PATH) or {}

print(f"Total de treinos executados carregados: {len(workouts)}")

# Extrair lista de rotinas do Hevy
def extract_routines_list(d):
    if isinstance(d, list):
        return [x for x in d if isinstance(x, dict)]
    if isinstance(d, dict):
        if "routines" in d:
            sub = d["routines"]
            if isinstance(sub, list):
                return [x for x in sub if isinstance(x, dict)]
            if isinstance(sub, dict) and "routines" in sub:
                return [x for x in sub["routines"] if isinstance(x, dict)]
    return []

routines = extract_routines_list(routines_data)
if not routines:
    routines = extract_routines_list(routines_all)

print(f"Total de rotinas/templates encontrados: {len(routines)}")

md_lines = []
md_lines.append("# 🏋️ Meus Treinos - Divisões A e B (Completo)")
md_lines.append("\n> Este documento contém a estrutura detalhada de todos os seus treinos das divisões **A** e **B** (incluindo divisões Upper/Lower, séries, repetições, faixas de carga e notas dos exercícios extraídos do Hevy).\n")

# Seção 1: Rotinas / Templates Atuais (Templates oficiais cadastrados)
if routines:
    md_lines.append("## 📋 1. Rotinas Oficiais / Templates Salvos no Hevy\n")
    for r in routines:
        title = r.get("title") or r.get("name") or "Rotina"
        updated = r.get("updated_at", "")[:10]
        md_lines.append(f"### 📌 {title}")
        if updated:
            md_lines.append(f"*Última atualização do template: {updated}*\n")
        
        exercises = r.get("exercises", [])
        if not exercises:
            md_lines.append("_Nenhum exercício cadastrado nesta rotina._\n")
            continue
            
        md_lines.append("| # | Exercício | Séries | Cargas / Faixa de Repetições | Descanso |")
        md_lines.append("|---|-----------|--------|------------------------------|----------|")
        
        for idx, ex in enumerate(exercises, 1):
            ex_title = ex.get("title") or "Exercício"
            notes = ex.get("notes")
            rest = ex.get("rest_seconds")
            rest_str = f"{rest}s" if rest else "-"
            sets = ex.get("sets", [])
            num_sets = len(sets)
            
            set_details = []
            for s in sets:
                s_type = s.get("type", "normal")
                w = s.get("weight_kg")
                r_range = s.get("rep_range")
                reps = s.get("reps")
                
                parts = []
                if s_type == "warmup":
                    parts.append("[Aquec]")
                elif s_type == "drop":
                    parts.append("[Drop]")
                
                if w is not None:
                    parts.append(f"{w}kg")
                if reps is not None:
                    parts.append(f"{reps} reps")
                elif r_range:
                    parts.append(f"{r_range.get('start', '?')}-{r_range.get('end', '?')} reps")
                elif s.get("duration_seconds"):
                    dur = s.get("duration_seconds")
                    mins = dur // 60
                    secs = dur % 60
                    parts.append(f"{mins}m{secs}s" if mins else f"{secs}s")
                elif s.get("distance_meters"):
                    parts.append(f"{s.get('distance_meters')}m")
                
                set_details.append(" ".join(parts) if parts else "1 set")
            
            sets_summary = ", ".join(set_details) if set_details else f"{num_sets} séries"
            if notes:
                ex_title += f"<br><sub>*Nota: {notes}*</sub>"
                
            md_lines.append(f"| {idx} | **{ex_title}** | {num_sets} | {sets_summary} | {rest_str} |")
        md_lines.append("\n---\n")

# Seção 2: Histórico e Estrutura dos Treinos A e B Executados em 2026
md_lines.append("## ⚡ 2. Estrutura dos Treinos A e B Realizados em 2026\n")

# Lista de títulos para agrupar em ordem lógica de A e B
target_groups = [
    # Bloco A (Upper / Lower A)
    "LOWER & ABS A1", "UPPER BODY A2", "LOWER & ABS A3", "UPPER BODY A4",
    # Bloco B (Upper / Lower B)
    "LOWER & ABS B1", "UPPER BODY B2", "LOWER & ABS B3", "UPPER BODY B4",
    # Bloco Numérico 2.0
    "1️⃣ LOWER BODY 2.0", "1️⃣ LOWER & ABS 2.0", "1️⃣ UPPER BODY 2.0",
    "2️⃣ LOWER BODY 2.0", "2️⃣ UPPER BODY 2.0", "2️⃣ UPPER BODY B2",
    "3️⃣ LOWER BODY 2.1 [UPDATED]", "3️⃣ UPPER BODY 2.0",
    "4️⃣ LOWER & ABS 2.0", "4️⃣ LOWER BODY 2.0", "4️⃣ UPPER BODY 2.0",
    "5️⃣ UPPER BODY 2.0",
    # Específicos e Variações
    "Chest 😏", "Chest 😌", "LEGS 2.0 [BETA] 🏋🏽‍♂️", "SUPS 2.0 [BETA] 🦾", 
    "Legs 🏋🏼‍♂️", "Legs 🏋🏽‍♂️", "Quad Crusher 🏋🏽‍♂️", "The complete upper 💯"
]

# Incluir qualquer outro treino com A ou B ou Upper/Lower não listado acima
other_titles = set()
for w in workouts:
    t = w.get("title") or w.get("name") or ""
    if t and t not in target_groups and any(k in t.upper() for k in ["A1", "A2", "A3", "A4", "B1", "B2", "B3", "B4", "UPPER", "LOWER", "LEGS"]):
        other_titles.add(t)

all_target_titles = target_groups + sorted(list(other_titles))

for t in all_target_titles:
    matching = [w for w in workouts if (w.get("title") or w.get("name")) == t]
    if not matching:
        continue
    
    matching.sort(key=lambda x: x.get("start_time") or x.get("created_at") or "", reverse=True)
    sample = matching[0]
    
    date_str = sample.get("start_time") or sample.get("created_at") or ""
    date_formatted = date_str[:10] if date_str else "N/A"
    
    md_lines.append(f"### 🏋️ {t}")
    md_lines.append(f"- **Última execução:** {date_formatted}")
    md_lines.append(f"- **Total de vezes realizado em 2026:** {len(matching)}x")
    
    exercises = sample.get("exercises", [])
    if not exercises:
        md_lines.append("_Nenhum exercício registrado neste treino._\n")
        continue
        
    md_lines.append("\n| # | Exercício | Séries Realizadas (Carga × Reps) | Volume Total |")
    md_lines.append("|---|-----------|----------------------------------|--------------|")
    
    total_workout_vol = 0
    
    for idx, ex in enumerate(exercises, 1):
        ex_title = ex.get("title") or "Exercício"
        notes = ex.get("notes")
        sets = ex.get("sets", [])
        
        set_strings = []
        ex_vol = 0
        
        for s_idx, s in enumerate(sets, 1):
            w = s.get("weight_kg")
            r = s.get("reps")
            dist = s.get("distance_meters")
            dur = s.get("duration_seconds")
            s_type = s.get("type", "normal")
            
            tag = ""
            if s_type == "warmup":
                tag = "(Aquec.) "
            elif s_type == "drop":
                tag = "(Drop) "
                
            if w is not None and r is not None:
                set_strings.append(f"**S{s_idx}:** {tag}{w}kg × {r}")
                ex_vol += (w * r)
            elif r is not None:
                set_strings.append(f"**S{s_idx}:** {tag}{r} reps")
            elif dist is not None:
                dur_str = f" ({dur//60}m{dur%60}s)" if dur else ""
                set_strings.append(f"**S{s_idx}:** {dist}m{dur_str}")
            elif dur is not None:
                set_strings.append(f"**S{s_idx}:** {dur//60}m{dur%60}s" if dur >= 60 else f"**S{s_idx}:** {dur}s")
            else:
                set_strings.append(f"**S{s_idx}:** 1 set")
                
        total_workout_vol += ex_vol
        sets_desc = " • ".join(set_strings) if set_strings else f"{len(sets)} séries"
        vol_str = f"{ex_vol:,.0f} kg".replace(",", ".") if ex_vol > 0 else "-"
        
        if notes:
            ex_title += f"<br><sub>*Obs: {notes}*</sub>"
            
        md_lines.append(f"| {idx} | **{ex_title}** | {sets_desc} | {vol_str} |")
        
    md_lines.append(f"\n> **Volume Total do Treino:** {total_workout_vol:,.0f} kg\n".replace(",", "."))
    md_lines.append("---\n")

content = "\n".join(md_lines)
OUTPUT_MD.write_text(content, encoding="utf-8")
print(f"[OK] Arquivo gerado com sucesso em: {OUTPUT_MD}")

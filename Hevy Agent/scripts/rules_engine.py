import json
import os
from datetime import datetime, timedelta
from scripts.follow_tracker import is_in_grace_period, load_history
from scripts.supabase_store import load_store, save_store

_PATH_TO_KV = {
    "config/whitelist.json": "whitelist",
    "config/blacklist.json": "blacklist",
    "config/hunterlist.json": "hunterlist",
    "data/frozen_list.json": "frozen_list",
    "config/settings.json": "settings",
}

def load_json(file_path, default):
    kv_key = _PATH_TO_KV.get(file_path)
    if kv_key:
        return load_store(kv_key, file_path, default)
    if os.path.exists(file_path):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (IOError, json.JSONDecodeError) as e:
            print(f"[!] Erro ao carregar {file_path}: {e}")
    return default

def save_json(file_path, data):
    kv_key = _PATH_TO_KV.get(file_path)
    if kv_key:
        save_store(kv_key, file_path, data)
        return
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

class RulesEngine:
    def __init__(self):
        self.whitelist_path = "config/whitelist.json"
        self.blacklist_path = "config/blacklist.json"
        self.hunterlist_path = "config/hunterlist.json"
        self.frozen_path = "data/frozen_list.json"
        self.settings_path = "config/settings.json"
        
        self.settings = load_json(self.settings_path, {})
        
        # Extrai usernames da whitelist (suporta string ou objeto com 'username')
        whitelist_raw = load_json(self.whitelist_path, {}).get("whitelist", [])
        self.whitelist = {u if isinstance(u, str) else u.get("username") for u in whitelist_raw if u}
        
        # Extrai usernames da blacklist (suporta string ou objeto com 'username')
        blacklist_raw = load_json(self.blacklist_path, {}).get("blacklist", [])
        self.blacklist = {u if isinstance(u, str) else u.get("username") for u in blacklist_raw if u}
        
        # Extrai usernames da hunterlist (suporta string ou objeto com 'username')
        hunterlist_raw = load_json(self.hunterlist_path, {}).get("hunterlist", [])
        self.hunterlist = {u if isinstance(u, str) else u.get("username") for u in hunterlist_raw if u}
        
        self.frozen_list = load_json(self.frozen_path, {}) # {username: timestamp}

    def is_frozen(self, username):
        username = username.lower()
        
        # Proteção: Hunterlist ignora o congelador
        if username in self.hunterlist:
            return False
            
        if username not in self.frozen_list:
            return False
        
        frozen_date = datetime.fromisoformat(self.frozen_list[username])
        days = self.settings.get("frozen_days", 90)
        return datetime.now() < frozen_date + timedelta(days=days)

    def get_targets(self, following_set, followers_set):
        """
        Aplica a hierarquia de regras para decidir quem remover.
        """
        # Pessoas que sigo e não seguem de volta
        not_following_back = following_set - followers_set
        
        # Pessoas que sigo, ME SEGUEM de volta, mas vieram da hunterlist
        hunter_seguidores = (following_set & followers_set) & self.hunterlist
        
        # Junta os dois grupos
        base_targets = not_following_back | hunter_seguidores
        
        # 1. Whitelist: Intocáveis (protege apenas de regras base, não de blacklist)
        targets = base_targets - self.whitelist

        # 1.2. Carência (grace_days, padrão 30 dias): protege quem foi seguido recentemente
        grace_days = self.settings.get("grace_days", 30)
        if grace_days > 0:
            history = load_history()
            in_grace = {u for u in targets if is_in_grace_period(u, grace_days=grace_days, history=history)}
            if in_grace:
                targets = targets - in_grace
                print(f"[*] CARÊNCIA ({grace_days}d): {len(in_grace)} perfis protegidos aguardando SDV.")
        
        # 2. Blacklist: Prioridade Máxima
        blacklist_targets = following_set & self.blacklist
        
        # 3. Frozen List: Auto-Perdão (Regra Nova)
        # Se o usuário está seguindo ativamente alguém do congelador, nós a perdoamos em vez de dar unfollow.
        frozen_in_following = {u for u in following_set if self.is_frozen(u)}
        if frozen_in_following:
            for u in frozen_in_following:
                self.remove_from_frozen(u)
            print(f"[*] AUTO-PERDÃO: {len(frozen_in_following)} pessoas perdoadas do congelador por estarem na lista de seguindo.")
        
        # Junta tudo. Blacklist sobrepõe qualquer proteção.
        final_targets = targets | blacklist_targets
        
        return final_targets

    def add_to_frozen(self, username):
        username = username.lower()
        
        # Proteção: Hunterlist nunca entra no congelador
        if username in self.hunterlist:
            return
            
        self.frozen_list[username] = datetime.now().isoformat()
        save_json(self.frozen_path, self.frozen_list)

    def remove_from_frozen(self, username):
        username = username.lower()
        if username in self.frozen_list:
            del self.frozen_list[username]
            save_json(self.frozen_path, self.frozen_list)

    def purge_expired_frozen(self):
        """Remove da Frozen List perfis cujo prazo (frozen_days) já expirou."""
        days = self.settings.get("frozen_days", 90)
        now = datetime.now()
        expired = []
        for username, ts in list(self.frozen_list.items()):
            try:
                frozen_date = datetime.fromisoformat(ts)
                if now >= frozen_date + timedelta(days=days):
                    expired.append(username)
            except (TypeError, ValueError):
                continue

        if expired:
            for u in expired:
                del self.frozen_list[u]
            save_json(self.frozen_path, self.frozen_list)

        return expired

    def sync_lists_from_browser(self, browser_sync):
        """Sincroniza as listas vindas da extensão (localStorage)."""
        if not browser_sync:
            return
        
        if "whitelist" in browser_sync:
            self.whitelist.update(browser_sync["whitelist"])
            save_json(self.whitelist_path, {"whitelist": list(self.whitelist)})
            
        if "blacklist" in browser_sync:
            self.blacklist.update(browser_sync["blacklist"])
            save_json(self.blacklist_path, {"blacklist": list(self.blacklist)})

if __name__ == "__main__":
    # Teste de lógica
    engine = RulesEngine()
    following = {"amigo1", "chato1", "enemy1", "random1", "presa1"}
    followers = {"amigo1", "presa1"} # amigo1 e presa1 seguem de volta
    
    engine.whitelist.add("amigo1")
    engine.blacklist.add("enemy1")
    engine.hunterlist.add("presa1")
    engine.frozen_list["random1"] = datetime.now().isoformat() # random1 está congelado
    
    targets = engine.get_targets(following, followers)
    print(f"Seguindo: {following}")
    print(f"Alvos para remoção: {targets}")
    # Esperado: {'chato1', 'enemy1', 'presa1'} (random1 tá frozen, amigo1 tá na whitelist)

import time
import random
import requests
from scripts.logger import log_error, log_warning
from scripts.safety_guard import is_circuit_breaker_active, trip_circuit_breaker

def handle_rate_limit(attempt: int, label: str):
    """
    Executa um 'Sono de Segurança' (Exponential Backoff) quando a API retorna 429.
    O tempo de espera aumenta a cada tentativa falha, com um jitter para evitar padrões exatos.
    """
    # 1ª tentativa -> ~30s
    # 2ª tentativa -> ~1min
    # 3ª tentativa -> ~2min
    # 4ª tentativa -> ~4min
    # Máximo: 5 minutos
    base_delay = min(300, 15 * (2 ** attempt))
    jitter = random.uniform(2, 10)
    sleep_time = base_delay + jitter
    
    print(f"    [!] {label}: Limite de requisições excedido (HTTP 429).")
    print(f"    [!] Entrando em Sono de Segurança por {int(sleep_time)} segundos (Tentativa {attempt+1})...")
    time.sleep(sleep_time)


def safe_get(url, headers, label="", silent=False, max_retries=4):
    """GET com tratamento de erros, logs e sistema anti-ban (Backoff Exponencial)."""
    active, reason = is_circuit_breaker_active()
    if active:
        if not silent:
            print(f"    [⚡] {label}: Disjuntor ativo ({reason}). Abortando requisição.")
        return None

    for attempt in range(max_retries):
        try:
            r = requests.get(url, headers=headers, timeout=20)
            
            if r.status_code == 200:
                return r.json()
                
            elif r.status_code == 429:
                if not silent:
                    log_warning(f"Rate Limit (429) em {url} - Tentativa {attempt+1}")
                if attempt < max_retries - 1:
                    handle_rate_limit(attempt, label)
                    continue
                else:
                    print(f"    [!] {label}: Desistindo após {max_retries} bloqueios seguidos (429).")
                    trip_circuit_breaker("Rate Limit (HTTP 429) persistente", minutes=45)
                    return None
                    
            elif r.status_code in (401, 403):
                if not silent:
                    log_warning(f"Sessão/Token inválido ({r.status_code}) em {url}")
                    print(f"    [!] {label}: Sessão/Token inválido ({r.status_code})")
                trip_circuit_breaker(f"Sessão expirada (HTTP {r.status_code})", minutes=45, requires_reauth=True)
                return None
                
            else:
                if not silent:
                    log_warning(f"HTTP {r.status_code} em {url}")
                    print(f"    [!] {label}: HTTP {r.status_code}")
                return None
                
        except Exception as e:
            if not silent:
                log_error(f"Conexão falhou: {url}", exc=e)
                print(f"    [!] {label}: {e}")
            
            # Se for erro de conexão (timeout, reset), podemos tentar denovo
            if attempt < max_retries - 1:
                time.sleep(random.uniform(5, 10))
                continue
            return None
            
    return None


def safe_post(url, headers, json_data, label="", silent=False, max_retries=4):
    """POST com tratamento de erros, logs e sistema anti-ban."""
    active, reason = is_circuit_breaker_active()
    if active:
        if not silent:
            print(f"    [⚡] {label}: Disjuntor ativo ({reason}). Abortando requisição.")
        return None

    for attempt in range(max_retries):
        try:
            r = requests.post(url, headers=headers, json=json_data, timeout=15)
            
            if r.status_code in (200, 201, 204):
                try:
                    return r.json()
                except ValueError:
                    return {"status": "success", "code": r.status_code}
                    
            elif r.status_code == 429:
                if not silent:
                    log_warning(f"Rate Limit (429) em {url} - Tentativa {attempt+1}")
                if attempt < max_retries - 1:
                    handle_rate_limit(attempt, label)
                    continue
                else:
                    print(f"    [!] {label}: Desistindo após {max_retries} bloqueios seguidos (429).")
                    trip_circuit_breaker("Rate Limit (HTTP 429) persistente", minutes=45)
                    return None
                    
            elif r.status_code in (401, 403):
                if not silent:
                    log_warning(f"Sessão/Token inválido ({r.status_code}) POST em {url}")
                    print(f"    [!] {label}: Sessão/Token inválido ({r.status_code})")
                trip_circuit_breaker(f"Sessão expirada (HTTP {r.status_code})", minutes=45, requires_reauth=True)
                return None
                
            else:
                if not silent:
                    log_warning(f"HTTP {r.status_code} POST em {url}")
                    print(f"    [!] {label}: HTTP {r.status_code}")
                return None
                
        except Exception as e:
            if not silent:
                log_error(f"Conexão falhou (POST): {url}", exc=e)
                print(f"    [!] {label}: Erro na requisição POST: {e}")
            
            if attempt < max_retries - 1:
                time.sleep(random.uniform(5, 10))
                continue
            return None
            
    return None

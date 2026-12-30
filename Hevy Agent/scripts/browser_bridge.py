import os
import json
import asyncio
import subprocess
import shutil
import time
from datetime import datetime

# Fix para "Assertion failed: process_title" no Windows (libuv/Node.js)
os.environ["NODE_SKIP_PLATFORM_CHECK"] = "1"

from scripts.logger import log_info, log_error, log_warning
from scripts.supabase_store import load_store, save_store

def save_session(data):
    """Salva os dados da sessão no Supabase e em config/session.json"""
    if data and not data.get("username"):
        data["username"] = "Logado"
    save_store("session", "config/session.json", data)
    log_info(f"Sessão salva para o usuário: @{data.get('username')}")

def load_session():
    """Carrega a sessão do Supabase (com fallback para config/session.json)"""
    return load_store("session", "config/session.json", None)

def validate_token(token):
    """Valida se o token ainda é aceito pela API do Hevy."""
    if not token or len(token) < 10:
        return False
    
    url = "https://api.hevyapp.com/account"
    headers = {
        "authorization": f"Bearer {token}",
        "auth-token": token,
        "x-api-key": "shelobs_hevy_web",
        "accept": "application/json"
    }
    try:
        import requests
        r = requests.get(url, headers=headers, timeout=5)
        return r.status_code == 200
    except (requests.RequestException, Exception) as e:
        log_warning(f"Erro ao validar token: {e}")
        return False


def login_with_credentials():
    """Renova o token diretamente via POST https://api.hevyapp.com/login usando HEVY_EMAIL e HEVY_PASSWORD."""
    email = (os.environ.get("HEVY_EMAIL") or os.environ.get("HEVY_USERNAME") or "").strip()
    password = os.environ.get("HEVY_PASSWORD") or ""
    if not email or not password:
        return None

    import requests
    try:
        print("[*] Renovando sessão automaticamente via API do Hevy...")
        r = requests.post(
            "https://api.hevyapp.com/login",
            headers={
                "x-api-key": "shelobs_hevy_web",
                "content-type": "application/json",
                "accept": "application/json, text/plain, */*",
                "hevy-platform": "web",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            },
            json={"emailOrUsername": email, "password": password},
            timeout=10,
        )
        if r.status_code != 200:
            log_warning(f"Auto-login Hevy retornou HTTP {r.status_code}")
            print(f"[!] Auto-login Hevy falhou (HTTP {r.status_code}). Verifique HEVY_EMAIL/HEVY_PASSWORD.")
            return None

        payload = r.json() if r.content else {}
        token = payload.get("auth_token") or payload.get("token") or payload.get("access_token")
        if not token or len(str(token)) < 10:
            log_warning("Auto-login Hevy não retornou auth_token válido.")
            return None

        token = str(token)
        username = payload.get("username")
        if not username:
            try:
                acc_r = requests.get(
                    "https://api.hevyapp.com/account",
                    headers={
                        "authorization": f"Bearer {token}",
                        "auth-token": token,
                        "x-api-key": "shelobs_hevy_web",
                        "accept": "application/json",
                    },
                    timeout=5,
                )
                if acc_r.status_code == 200:
                    acc = acc_r.json()
                    if isinstance(acc, list) and acc:
                        acc = acc[0]
                    if isinstance(acc, dict):
                        username = acc.get("username")
            except Exception:
                pass

        data = {
            "token": token,
            "username": username or "thairlananjos",
            "source": "auto_login",
            "updated_at": datetime.utcnow().isoformat() + "Z",
        }
        save_session(data)
        print(f"[OK] Token renovado automaticamente via API para @{data['username']}!")
        return data
    except Exception as e:
        log_error("Erro no auto-login Hevy", exc=e)
        print(f"[!] Erro no auto-login Hevy: {e}")
        return None

async def get_browser_data(headless=True):
    """
    Tenta pescar o token via Playwright usando o canal do Microsoft Edge.
    Procura em: localStorage, sessionStorage E cookies
    """
    user_data_dir = os.path.abspath(os.path.join(os.getcwd(), "data", "browser_profile"))
    if not headless:
        user_data_dir = os.path.join(user_data_dir, "interactive")

    print(f"[*] Sincronizando via Google Chrome ({'oculto' if headless else 'janela de login'})...")
    from playwright.async_api import async_playwright
    
    async with async_playwright() as p:
        context = None
        try:
            # channel="chrome" força o uso do Chrome instalado no Windows
            context = await p.chromium.launch_persistent_context(
                user_data_dir,
                channel="chrome",
                headless=headless,
                args=["--disable-blink-features=AutomationControlled"]
            )
            
            page = context.pages[0] if context.pages else await context.new_page()
            
            extract_script = """
            () => {
                // DEBUG: Mostra o que está no localStorage
                const allKeys = Object.keys(localStorage);
                const debug = {
                    found_keys: allKeys,
                    account_key_exists: allKeys.includes('ACCOUNT_LOCAL_STORAGE_KEY')
                };
                
                // Estratégia 1: ACCOUNT_LOCAL_STORAGE_KEY (original)
                let accountDataRaw = localStorage.getItem('ACCOUNT_LOCAL_STORAGE_KEY');
                if (accountDataRaw) {
                    try {
                        const accountData = JSON.parse(accountDataRaw);
                        const token = accountData.token || accountData.access_token || accountData.jwt;
                        if (token && token.length > 10) {  // Token deve ter tamanho mínimo
                            const followCountsRaw = localStorage.getItem('FOLLOW_COUNTS_STORAGE_KEY');
                            return {
                                token: token,
                                username: accountData.username || accountData.user?.username || 'unknown',
                                user_id: accountData.id || accountData.user?.id || 'unknown',
                                counts: followCountsRaw ? JSON.parse(followCountsRaw) : null,
                                source: 'localStorage_account_key'
                            };
                        }
                    } catch(e) {
                        debug.accountRaw_error = e.message;
                    }
                }
                
                // Estratégia 2: Procura em QUALQUER chave com 'token'
                for (let key of allKeys) {
                    if (!key.includes('token') && !key.includes('account') && !key.includes('user')) continue;
                    try {
                        const value = localStorage.getItem(key);
                        const parsed = JSON.parse(value);
                        if (parsed && typeof parsed === 'object') {
                            for (let [k, v] of Object.entries(parsed)) {
                                if ((k.includes('token') || k.includes('access')) && typeof v === 'string' && v.length > 10) {
                                    return {
                                        token: v,
                                        username: parsed.username || parsed.user?.username || 'unknown',
                                        user_id: parsed.id || parsed.user?.id || 'unknown',
                                        source: 'localStorage_nested_' + key + '_' + k
                                    };
                                }
                            }
                        }
                    } catch(e) {}
                }
                
                // Estratégia 3: Procura em sessionStorage + IndexedDB-like structures
                for (let key of Object.keys(sessionStorage)) {
                    try {
                        const value = JSON.parse(sessionStorage.getItem(key));
                        if (value && (value.token || value.access_token)) {
                            const token = value.token || value.access_token || value.jwt;
                            if (token && token.length > 10) {
                                return {
                                    token: token,
                                    username: value.username || value.user?.username || 'unknown',
                                    user_id: value.id || value.user?.id || 'unknown',
                                    source: 'sessionStorage_' + key
                                };
                            }
                        }
                    } catch(e) {}
                }
                
                return null;
            }
            """

            try:
                await page.goto("https://hevy.com/login?postLoginPath=%2F", wait_until="domcontentloaded", timeout=30000)
            except Exception as e:
                log_warning(f"Erro ao navegar para hevy.com: {e}")
                pass
            
            max_checks = 30 if headless else 600  # 30s headless, 10min visível
            checks_count = 0
            last_url = None
            
            for check_num in range(max_checks):
                checks_count += 1
                try:
                    # ✅ STRATEGY 1: Tenta extrair de COOKIES (principal)
                    cookies = await context.cookies()
                    
                    # Procura por access-token cookie
                    for cookie in cookies:
                        name = cookie.get('name', '')
                        value = cookie.get('value', '')
                        
                        if name == 'access-token' and len(value) > 10:
                            # Valida o token ANTES de aceitar
                            if not validate_token(value):
                                print(f"\n[!] Cookie 'access-token' encontrado mas EXPIRADO. Limpando...")
                                try:
                                    await context.clear_cookies()
                                except:
                                    pass
                                break  # Sai do loop de cookies, tenta localStorage
                            
                            print(f"\n✅ TOKEN VÁLIDO EM COOKIE!")
                            print(f"   Cookie: access-token")
                            print(f"   Valor: {value[:50]}...")
                            
                            # Tenta extrair username
                            try:
                                account_script = """
                                () => {
                                    const account = localStorage.getItem('ACCOUNT_LOCAL_STORAGE_KEY');
                                    if (account) return JSON.parse(account).username;
                                    return null;
                                }
                                """
                                username = await page.evaluate(account_script)
                            except:
                                username = 'logado'
                            
                            data = {
                                'token': value,
                                'username': username if username else 'logado',
                                'source': 'cookie_access-token'
                            }
                            
                            log_info(f"✅ Token validado em cookie: access-token")
                            save_session(data)
                            await context.close()
                            return data
                    
                    # ✅ STRATEGY 2: Tenta extrair de localStorage (fallback)
                    current_url = page.url
                    if current_url != last_url and not headless and check_num > 0:
                        print(f"[*] Página: {current_url}")
                        last_url = current_url
                    
                    data = await page.evaluate(extract_script)
                    if data and data.get('token'):
                        # Valida antes de aceitar
                        if validate_token(data['token']):
                            print(f"\n✅ TOKEN VÁLIDO EM LOCALSTORAGE!")
                            print(f"   Usuário: {data.get('username', 'desconhecido')}")
                            print(f"   Fonte: {data.get('source')}")
                            
                            log_info(f"✅ Token validado! Fonte: {data.get('source')}")
                            if not headless:
                                try:
                                    await page.evaluate("document.title = '[OK] LOGIN DETECTADO!';")
                                except:
                                    pass
                            data['source'] = 'playwright_edge'
                            save_session(data)
                            await context.close()
                            return data
                        else:
                            if check_num == 0 or check_num % 10 == 0:
                                print(f"[!] Token no localStorage está expirado, aguardando refresh...")
                except Exception as e:
                    if not headless and check_num % 30 == 0:
                        print(f"[!] Erro ao extrair token: {e}")

                # Checa se a EXTENSÃO capturou em outra instância do Chrome
                ext_session = load_session()
                if ext_session and ext_session.get('token'):
                    try:
                        if validate_token(ext_session['token']):
                            log_info(f"Token carregado da extensão")
                            print(f"✅ Token carregado da extensão")
                            await context.close()
                            return ext_session
                    except:
                        pass

                # Feedback visual progressivo
                if not headless:
                    if check_num == 0:
                        print(f"[⏳] Aguardando login no Chrome...")
                        print(f"[*] Após fazer login, pressione Enter ou aguarde detecção automática")
                    elif check_num == 5:
                        print(f"[*] Procurando token em cookies e localStorage...")
                    elif check_num > 0 and check_num % 20 == 0:
                        elapsed = check_num
                        remaining = max_checks - check_num
                        print(f"[*] Aguardando... {elapsed}s (timeout em {remaining}s)")
                else:
                    # Feedback no headless também
                    if check_num == 5:
                        print(f"[*] Procurando token no localStorage (headless)...")
                    elif check_num > max_checks // 2:
                        print(f"[!] Timeout em modo headless, mudando para visível...")
                        log_warning("Permanece em modo headless sem detectar login")
                        break
                    
                await asyncio.sleep(1)

            await context.close()
            
            if checks_count > 0 and not headless:
                log_error(f"Token não detectado após {checks_count} tentativas (máx: {max_checks})")
                print(f"[!] ⏱️  Timeout: token não foi encontrado no localStorage/sessionStorage")
                print(f"[*] Sugestões:")
                print(f"    • Certifique-se de que fez login em https://hevy.com")
                print(f"    • Aguarde a página carregar completamente")
                print(f"    • Pode tentar novamente com -force flag")
            
            return None
            
        except Exception as e:
            if context:
                try:
                    await context.close()
                except:
                    pass
            
            if "Target page, context or browser has been closed" in str(e):
                log_warning("Navegador foi fechado pelo usuário")
                return None
            
            log_error(f"Erro na sincronização do browser: {e}")
            print(f"[!] Erro: {e}")
            return None

def run_sync(force=False):
    """Coordena a sincronização priorizando a Extensão do Chrome e o Edge."""
    # 0. Tenta session.json / Supabase (se ainda válido)
    session = load_session()
    if session and session.get("token") and not force:
        if validate_token(session["token"]):
            print(f"[OK] Token válido carregado (fonte: {session.get('source', 'session.json')})")
            return session
        else:
            print("[!] Token em session está expirado. Tentando renovação automática...")

    # 0.5 Auto-login via credenciais (HEVY_EMAIL + HEVY_PASSWORD) — funciona 100% na nuvem sem navegador
    cred_session = login_with_credentials()
    if cred_session and cred_session.get("token") and validate_token(cred_session["token"]):
        return cred_session

    # Em nuvem / CI (GitHub Actions), nunca abrir Playwright
    if os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS") or os.environ.get("HEVY_CLOUD_MODE"):
        print("[!] Modo nuvem ativo: defina HEVY_EMAIL e HEVY_PASSWORD nos Secrets ou abra hevy.com no Chrome com o Web Companion para renovar o token.")
        return None

    try:
        import playwright  # noqa: F401
    except ImportError:
        print("[!] Playwright não instalado neste ambiente. Renove o token abrindo hevy.com no Chrome com a extensão.")
        return None

    # 1. Tenta Chrome Oculto (headless)
    data = asyncio.run(get_browser_data(headless=True))
    if data and data.get('token'):
        if validate_token(data['token']):
            return data
        else:
            print("[!] Token do Chrome (headless) expirado.")
    
    # 2. Tenta Chrome Visível (login manual)
    print("\n[!] Login necessário. Abrindo Chrome...")
    print("[*] Faça login em hevy.com e aguarde a detecção automática.")
    data = asyncio.run(get_browser_data(headless=False))
    if data and data.get('token'):
        if validate_token(data['token']):
            return data
        else:
            print("[!] Token do Chrome continua expirado após login.")
            print("[*] Tente abrir hevy.com no Chrome com a extensão Hevy Agent.")
    
    return None

if __name__ == "__main__":
    run_sync(force=True)

"""
Gerenciador de Treinos do Hevy
Extrai e gerencia treinos da API do Hevy
"""

import requests
import json
import sys
import os
from datetime import datetime, timedelta, timezone

# Força UTF-8 no output
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

# --- CONFIGURAÇÃO ---
API_KEY = '80b5cc3b-0c3b-4e91-8c9c-8b1b4dc36eb5'
BASE_URL = 'https://api.hevyapp.com/v1'

def parse_date(date_str):
    """Parses ISO 8601 date string to datetime object."""
    try:
        # Python 3.7+ supports fromisoformat for some ISO strings.
        # Hevy returns: "2026-02-06T12:54:04+00:00"
        return datetime.fromisoformat(date_str)
    except Exception:
        # Fallback for older python or specific formats if needed
        try:
            # Removing the colon in timezone for older python support if necessary
            if date_str[-3] == ':':
                date_str = date_str[:-3] + date_str[-2:]
            return datetime.strptime(date_str, "%Y-%m-%dT%H:%M:%S%z")
        except Exception:
             # Final fallback attempt for strings without timezone or other formats
             return datetime.strptime(date_str.split('+')[0], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)

def get_workouts_since(start_date):
    """
    Busca todos os treinos realizados após 'start_date'.
    Pagina automaticamente até encontrar um treino mais antigo que a data limite.
    """
    endpoint = f"{BASE_URL}/workouts"
    headers = {
        'api-key': API_KEY, # Usando o header que funcionou
        'Content-Type': 'application/json'
    }
    all_workouts = []
    page = 1
    page_size = 10 # Tamanho da página
    keep_fetching = True

    print(f" Buscando treinos desde {start_date.strftime('%d/%m/%Y')}...")

    while keep_fetching:
        params = {
            'page': page,
            'pageSize': page_size
        }

        try:
            print(f"   ↳ Buscando página {page}...", end='\r')
            response = requests.get(endpoint, headers=headers, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            workouts_page = data.get('workouts', [])
            if not workouts_page:
                break

            for workout in workouts_page:
                # Obter data do treino
                date_str = workout.get('start_time', workout.get('startTime'))
                if not date_str:
                    continue
                workout_date = parse_date(date_str)

                # Comparar com data limite (ambas devem ter timezone ou não)
                # Assumindo que a API retorna com timezone, normalizamos start_date se necessário
                if workout_date >= start_date:
                    all_workouts.append(workout)
                else:
                    # Encontramos um treino mais antigo que o limite
                    # Como a lista geralmente é cronológica (mais novo -> mais antigo), podemos parar.
                    keep_fetching = False
                    # Não damos break aqui imediatamente caso a ordenação não seja garantida,
                    # mas em APIs de log geralmente é. Por segurança, podemos continuar a página ou parar.
                    # Para otimizar, assumimos ordem decrescente.
                    break
            page += 1

        except requests.exceptions.RequestException as e:
            print(f"\n[!] Erro na requisição (Página {page}): {e}")
            break

    print(f"\n[OK] Concluído! {len(all_workouts)} treinos encontrados no período.")
    return all_workouts

def save_to_json(data, filename='meus_treinos_hevy.json'):
    try:
        # Preserva metadados enriquecidos (preview_image, media, image_urls, username) se o arquivo já existir
        if os.path.exists(filename):
            try:
                with open(filename, 'r', encoding='utf-8') as old_f:
                    old_data = json.load(old_f)
                    old_items = old_data if isinstance(old_data, list) else (old_data.get('workouts_2026') or old_data.get('workouts') or [])
                    old_map = {w.get('id'): w for w in old_items if w.get('id')}
                    target_items = data if isinstance(data, list) else (data.get('workouts_2026') or data.get('workouts') or [])
                    for w in target_items:
                        wid = w.get('id')
                        if wid and wid in old_map:
                            for key in ['preview_image', 'media', 'image_urls', 'username', 'has_image']:
                                if key in old_map[wid] and key not in w:
                                    w[key] = old_map[wid][key]
            except Exception:
                pass
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        print(f" Dados salvos em: {filename}")
    except Exception as e:
        print(f"[!] Erro ao salvar arquivo: {e}")

def get_date_limit(option):
    now = datetime.now(timezone.utc)
    if option == '1': # Última semana (7 dias)
        return now - timedelta(days=7), "treinos_ultima_semana.json"
    elif option == '2': # Último mês (30 dias)
        return now - timedelta(days=30), "treinos_ultimo_mes.json"
    elif option == '3': # Este ano (desde 1 de Jan)
        return datetime(now.year, 1, 1, tzinfo=timezone.utc), f"treinos_ano_{now.year}.json"
    elif option == '4': # Últimos 3 meses
        return now - timedelta(days=90), "treinos_ultimos_3_meses.json"
    elif option == '5': # Últimos 6 meses
        return now - timedelta(days=180), "treinos_ultimos_6_meses.json"
    elif option == '6': # Tudo (limite alto)
        return now - timedelta(days=365*10), "todos_os_treinos.json"
    else:
        return None, None

def show_menu():
    print("\n📅 SELECIONE O PERÍODO PARA SALVAR TREINOS:")
    print("1 - Última semana (7 dias)")
    print("2 - Último mês (30 dias)")
    print("3 - Este ano (desde 01/Jan)")
    print("4 - Últimos 3 meses")
    print("5 - Últimos 6 meses")
    print("6 - Todos os treinos disponíveis")
    print("0 - Voltar ao menu")
    return input("\n👉 Opção: ")

def get_user_info():
    """Busca informações do usuário para personalizar o arquivo."""
    endpoint = f"{BASE_URL}/user/info"
    headers = {'api-key': API_KEY}
    try:
        response = requests.get(endpoint, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json().get('data', {})
        # Extrai username da URL (ex: https://hevy.com/user/thairlananjos)
        url = data.get('url', '')
        username = url.split('/')[-1] if url else 'usuario'
        return username
    except (requests.RequestException, json.JSONDecodeError, Exception) as e:
        print(f"Erro ao obter informações do usuário: {e}")
        return 'usuario'

def get_workouts_count():
    """Busca o total de treinos na conta."""
    endpoint = f"{BASE_URL}/workouts/count"
    headers = {'api-key': API_KEY}
    try:
        response = requests.get(endpoint, headers=headers, timeout=5)
        response.raise_for_status()
        return response.json().get('workout_count', 0)
    except (requests.RequestException, json.JSONDecodeError, Exception) as e:
        print(f"Erro ao contar treinos: {e}")
        return 0

def main():
    print("=" * 60)
    print("  HEVY WORKOUT EXTRACTOR")
    print("=" * 60)
    
    username = get_user_info()
    total_workouts = get_workouts_count()
    print(f"👤 Usuário: {username}")
    print(f"📊 Total de treinos na conta: {total_workouts}")
    
    # Modo Não-Interativo (Auto)
    if len(sys.argv) > 1 and sys.argv[1] == '--auto':
        print("[*] Modo automático (não-interativo) ativado.")
        option = '3' # Default: Este ano (desde 1 de Jan)
        date_limit, base_filename = get_date_limit(option)
        if date_limit:
            filename = f"{username}_{base_filename}"
            workouts = get_workouts_since(date_limit)
            if workouts:
                os.makedirs('output', exist_ok=True)
                save_path = os.path.join('output', filename)
                save_to_json(workouts, save_path)
            else:
                print("[!] Nenhum treino encontrado neste período.")
        return

    while True:
        option = show_menu()
        if option == '0':
            print("Voltando ao menu...\n")
            break
        
        date_limit, base_filename = get_date_limit(option)
        
        if date_limit:
            # Personaliza o nome do arquivo com o username
            filename = f"{username}_{base_filename}"
            
            workouts = get_workouts_since(date_limit)
            if workouts:
                # Exibe resumo
                print("\nResumo dos treinos encontrados:")
                for w in workouts[:5]: # Mostra apenas os 5 primeiros para não poluir
                    title = w.get('title', 'Sem título')
                    d = w.get('start_time', w.get('startTime', ''))[:10]
                    print(f"- {d}: {title}")
                if len(workouts) > 5:
                    print(f"... e mais {len(workouts)-5} treinos.")

                # Salva na pasta output
                os.makedirs('output', exist_ok=True)
                save_path = os.path.join('output', filename)
                save_to_json(workouts, save_path)
            else:
                print("[!] Nenhum treino encontrado neste período.")
            
            # Pergunta se quer continuar
            if input("\nDeseja realizar outra consulta? (s/n): ").lower() != 's':
                break
        else:
            print("[!] Opção inválida!")

    print("=" * 60)
    print("[OK] Processo concluído!")

if __name__ == "__main__":
    main()

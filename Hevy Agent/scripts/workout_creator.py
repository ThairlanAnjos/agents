"""
Criador de Treinos do Hevy
Importa treinos de arquivos JSON para a API do Hevy
"""

import requests
import json
import os
import shutil
import sys
from datetime import datetime

# Força UTF-8 no output
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

# --- CONFIGURAÇÃO ---
API_KEY = '80b5cc3b-0c3b-4e91-8c9c-8b1b4dc36eb5'
BASE_URL = 'https://api.hevyapp.com/v1'

INPUT_DIR = os.path.join('data', 'workouts_input')
PROCESSED_DIR = os.path.join('data', 'workouts_processed')

def create_workout(workout_data):
    """
    Envia o payload do treino para a API do Hevy.
    """
    endpoint = f"{BASE_URL}/workouts"
    headers = {
        'api-key': API_KEY,
        'Content-Type': 'application/json'
    }

    try:
        response = requests.post(endpoint, headers=headers, json=workout_data, timeout=15)
        response.raise_for_status()
        return True, response.json()
    except requests.exceptions.RequestException as e:
        error_msg = str(e)
        if hasattr(e, 'response') and e.response is not None:
            error_msg += f" | Resposta: {e.response.text}"
        return False, error_msg

def process_files():
    """
    Processa todos os arquivos JSON na pasta de entrada.
    """
    if not os.path.exists(INPUT_DIR):
        print(f"[!] Pasta de entrada não encontrada: {INPUT_DIR}")
        return

    files = [f for f in os.listdir(INPUT_DIR) if f.endswith('.json')]
    if not files:
        print(f"[!]  Nenhum arquivo JSON encontrado em {INPUT_DIR}")
        return

    print(f" Encontrados {len(files)} arquivos para processar...")

    for filename in files:
        file_path = os.path.join(INPUT_DIR, filename)
        print(f"\n Processando: {filename}...")

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            # Validação básica
            if 'workout' not in data:
                print(f"[!] Estrutura inválida (falta chave 'workout')")
                continue

            success, result = create_workout(data)

            if success:
                print(f"[OK] Treino criado com sucesso! ID: {result.get('workout', {}).get('id', 'N/A')}")
                # Mover para pasta de processados
                if not os.path.exists(PROCESSED_DIR):
                    os.makedirs(PROCESSED_DIR)
                # Adiciona timestamp ao nome do arquivo processado para evitar colisão
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                new_filename = f"{os.path.splitext(filename)[0]}_{timestamp}.json"
                dest_path = os.path.join(PROCESSED_DIR, new_filename)
                shutil.move(file_path, dest_path)
                print(f"📦 Arquivo movido para: {dest_path}")
            else:
                print(f"[!] Falha ao criar treino: {result}")

        except json.JSONDecodeError:
            print(f"[!] Erro ao ler JSON (arquivo corrompido ou mal formatado)")
        except Exception as e:
            print(f"[!] Erro inesperado: {e}")

def main():
    print("=" * 60)
    print("  HEVY WORKOUT CREATOR")
    print("=" * 60)
    process_files()
    print("\n" + "=" * 60)
    print("[OK] Processo de importação finalizado!")

if __name__ == "__main__":
    main()

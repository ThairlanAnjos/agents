"""
Gerador de Template para Criação de Treinos
Cria um prompt pronto para enviar para uma IA gerar o JSON do treino
"""

import json
import sys
from datetime import datetime

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

# Template de estrutura JSON do Hevy
HEVY_WORKOUT_STRUCTURE = {
    "workout": {
        "title": "Nome do Treino",
        "description": "Descrição opcional",
        "exercises": [
            {
                "title": "Nome do Exercício",
                "sets": [
                    {
                        "reps": 10,
                        "weight": 50,
                        "unit": "kg"
                    }
                ]
            }
        ]
    }
}

PROMPT_TEMPLATE = """
==============================================================================
[AI] PROMPT PARA IA - CRIAR TREINO NO HEVY
==============================================================================


Por favor, crie um treino no formato JSON abaixo seguindo a estrutura exata:

ESTRUTURA REQUERIDA:
{
    "workout": {
        "title": "Título do Treino",
        "description": "Descrição breve (opcional)",
        "exercises": [
            {
                "title": "Nome do Exercício",
                "sets": [
                    {
                        "reps": <número>,
                        "weight": <número>,
                        "unit": "kg" ou "lb"
                    }
                ]
            }
        ]
    }
}

INSTRUÇÕES:
- Crie um treino com base na descrição abaixo
- Use a estrutura JSON EXATAMENTE como mostrado
- Cada exercício pode ter múltiplos sets
- Mantenha os nomes dos exercícios em português
- Valide o JSON antes de enviar (sem vírgulas extras, aspas fechadas, etc)
- Copie APENAS o JSON gerado, sem explicações extras

==============================================================================
DESCREVA O TREINO QUE QUER CRIAR:
==============================================================================

[VOCÊ: Descreva aqui o treino desejado. Ex: "Quero um treino de peito e costas 
com 4 exercicios, focado em hipertrofia. Usar pesos moderados a pesados."]

==============================================================================
EXEMPLO DE RESPOSTA ESPERADA:
==============================================================================

{
    "workout": {
        "title": "Peito e Costas - Hipertrofia",
        "description": "Treino focado em ganho de massa muscular",
        "exercises": [
            {
                "title": "Supino Reto",
                "sets": [
                    {"reps": 10, "weight": 80, "unit": "kg"},
                    {"reps": 10, "weight": 80, "unit": "kg"},
                    {"reps": 8, "weight": 85, "unit": "kg"}
                ]
            },
            {
                "title": "Rosca Barra Reta",
                "sets": [
                    {"reps": 10, "weight": 40, "unit": "kg"},
                    {"reps": 10, "weight": 40, "unit": "kg"},
                    {"reps": 8, "weight": 45, "unit": "kg"}
                ]
            }
        ]
    }
}

==============================================================================
PRÓXIMOS PASSOS:
==============================================================================

1. Copie este template completo
2. Cole num chat com sua IA favorita (ChatGPT, Claude, etc)
3. Substitua a seção "DESCREVA O TREINO..." com seu treino
4. Copie APENAS o JSON da resposta
5. Salve em um arquivo JSON na pasta: data/workouts_input/
6. Volte ao menu e escolha "Criar Treinos" para fazer upload
7. O arquivo será movido para data/workouts_processed/

==============================================================================
"""

def copy_to_clipboard(text):
    """Copia texto para a área de transferência (Windows)"""
    try:
        import subprocess
        process = subprocess.Popen(['clip'], stdin=subprocess.PIPE)
        process.communicate(text.encode('utf-8'))
        return True
    except Exception as e:
        print(f"[!]  Não foi possível copiar para área de transferência: {e}")
        return False

def save_template_to_file():
    """Salva o template em um arquivo"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"workout_template_{timestamp}.txt"
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(PROMPT_TEMPLATE)
        print(f"\n[OK] Template salvo em: {filename}")
        return True
    except Exception as e:
        print(f"[!] Erro ao salvar: {e}")
        return False

def show_json_example():
    """Mostra um exemplo de JSON válido"""
    example = {
        "workout": {
            "title": "Treino de Exemplo - Perna",
            "description": "Treino completo de membros inferiores",
            "exercises": [
                {
                    "title": "Agachamento",
                    "sets": [
                        {"reps": 12, "weight": 100, "unit": "kg"},
                        {"reps": 10, "weight": 110, "unit": "kg"},
                        {"reps": 8, "weight": 120, "unit": "kg"}
                    ]
                },
                {
                    "title": "Leg Press",
                    "sets": [
                        {"reps": 12, "weight": 200, "unit": "kg"},
                        {"reps": 10, "weight": 220, "unit": "kg"}
                    ]
                },
                {
                    "title": "Extensora",
                    "sets": [
                        {"reps": 15, "weight": 60, "unit": "kg"},
                        {"reps": 15, "weight": 60, "unit": "kg"}
                    ]
                }
            ]
        }
    }
    print("\n" + "="*80)
    print(" EXEMPLO DE JSON VÁLIDO:")
    print("="*80 + "\n")
    print(json.dumps(example, indent=4, ensure_ascii=False))
    print("\n" + "="*80)

def main():
    print("="*80)
    print(" GERADOR DE TEMPLATE PARA CRIAÇÃO DE TREINO")
    print("="*80 + "\n")
    print("Este script ajuda você a criar um prompt perfeito para enviar a uma IA")
    print("e receber o JSON formatado corretamente para o Hevy.\n")
    print("O que você quer fazer?\n")
    print("1️⃣  - Ver o template completo (na tela)")
    print("2️⃣  - Copiar template para área de transferência")
    print("3️⃣  - Salvar template em arquivo")
    print("4️⃣  - Ver exemplo de JSON válido")
    print("5️⃣  - Ver a estrutura de um exercício")
    print("0️⃣  - Voltar ao menu\n")
    choice = input("Escolha uma opção: ").strip()
    if choice == "1":
        print(PROMPT_TEMPLATE)
    elif choice == "2":
        if copy_to_clipboard(PROMPT_TEMPLATE):
            print("\n[OK] Template copiado para a área de transferência!")
            print("Você pode colar em seu chat com a IA agora.")
    elif choice == "3":
        if save_template_to_file():
            print("\n Dica: Abra o arquivo no Notepad e copie o conteúdo")
            print("       para colar no seu chat com a IA")
    elif choice == "4":
        show_json_example()
    elif choice == "5":
        print("\n" + "="*80)
        print(" ESTRUTURA DE UM EXERCÍCIO:")
        print("="*80 + "\n")
        print("""
{
    "title": "Nome do Exercício",
    "sets": [
        {
            "reps": número de repetições (ex: 10),
            "weight": peso (ex: 50),
            "unit": "kg" ou "lb"
        }
    ]
}

EXEMPLO COM MÚLTIPLOS SETS:
{
    "title": "Supino Reto",
    "sets": [
        {"reps": 12, "weight": 70, "unit": "kg"},
        {"reps": 10, "weight": 80, "unit": "kg"},
        {"reps": 8, "weight": 90, "unit": "kg"}
    ]
}
        """)
    elif choice == "0":
        print("Voltando ao menu...\n")
    else:
        print("[!] Opção inválida!\n")

if __name__ == "__main__":
    main()

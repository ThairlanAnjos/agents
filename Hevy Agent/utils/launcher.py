#!/usr/bin/env python3
"""
🏋️ HEVY AGENT - Launcher GUI (Versão 2.0)
Interface gráfica profissional pra rodar scripts
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import subprocess
import threading
import os
import sys
import webbrowser
import time
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).parent.parent
SCRIPTS_DIR = ROOT / "scripts"
VENV_PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"

# Cores profissionais
COLORS = {
    "bg_primary": "#0f172a",      # Azul escuro profissional
    "bg_secondary": "#1e293b",    # Cinza azulado
    "bg_tertiary": "#334155",     # Cinza claro
    "accent": "#3b82f6",          # Azul brilhante
    "accent_hover": "#60a5fa",    # Azul mais claro
    "success": "#10b981",         # Verde
    "danger": "#ef4444",          # Vermelho
    "warning": "#f59e0b",         # Amarelo
    "text_primary": "#f1f5f9",    # Branco
    "text_secondary": "#cbd5e1",  # Cinza claro
}

class HevyLauncher:
    def __init__(self, root):
        self.root = root
        self.root.title("🏋️ HEVY AGENT - Launcher")
        self.root.geometry("1100x750")
        self.root.configure(bg=COLORS["bg_primary"])
        self.root.resizable(True, True)
        
        # Variáveis
        self.current_process = None
        self.is_running = False
        
        self.setup_styles()
        self.create_widgets()
        self.load_scripts()
        
    def setup_styles(self):
        """Configurar temas modernos"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Frame styles
        style.configure("Dark.TFrame", background=COLORS["bg_primary"])
        style.configure("Card.TFrame", background=COLORS["bg_secondary"], relief="flat")
        
        # Label styles
        style.configure("TLabel", background=COLORS["bg_primary"], foreground=COLORS["text_primary"])
        style.configure("Title.TLabel", font=("Segoe UI", 20, "bold"), background=COLORS["bg_primary"], foreground=COLORS["accent"])
        style.configure("Subtitle.TLabel", font=("Segoe UI", 12, "bold"), background=COLORS["bg_secondary"], foreground=COLORS["text_primary"])
        style.configure("Card.TLabel", background=COLORS["bg_secondary"], foreground=COLORS["text_secondary"], font=("Segoe UI", 9))
        
        # Button styles
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"))
        style.map("Accent.TButton",
                  background=[("pressed", COLORS["accent"]), ("!pressed", COLORS["accent"])],
                  foreground=[("pressed", COLORS["text_primary"])])
        
        style.configure("Danger.TButton", font=("Segoe UI", 10, "bold"))
        style.map("Danger.TButton",
                  background=[("pressed", COLORS["danger"]), ("!pressed", COLORS["danger"])],
                  foreground=[("pressed", COLORS["text_primary"])])
        
        # Listbox (manual styling)
        style.configure("Dark.TLabel", background=COLORS["bg_tertiary"], foreground=COLORS["text_primary"])
        
    def create_widgets(self):
        """Criar interface profissional"""
        # ═══════════════════════════════════════════════════════════
        # HEADER
        # ═══════════════════════════════════════════════════════════
        header = ttk.Frame(self.root, style="Card.TFrame")
        header.pack(fill=tk.X, padx=0, pady=0)
        
        header_inner = tk.Frame(header, bg=COLORS["bg_secondary"])
        header_inner.pack(fill=tk.X, padx=25, pady=20)
        
        title = tk.Label(header_inner, text="🏋️ HEVY AGENT", font=("Segoe UI", 24, "bold"), 
                        bg=COLORS["bg_secondary"], fg=COLORS["accent"])
        title.pack(side=tk.LEFT)
        
        self.status_label = tk.Label(header_inner, text="● Pronto", font=("Segoe UI", 11, "bold"),
                                    bg=COLORS["bg_secondary"], fg=COLORS["success"])
        self.status_label.pack(side=tk.RIGHT)
        
        divider = ttk.Frame(self.root, height=2, style="Dark.TFrame")
        divider.pack(fill=tk.X, padx=0, pady=0)
        
        # ═══════════════════════════════════════════════════════════
        # MAIN CONTENT (3 colunas)
        # ═══════════════════════════════════════════════════════════
        main_container = tk.Frame(self.root, bg=COLORS["bg_primary"])
        main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        main_container.grid_columnconfigure(0, weight=0)
        main_container.grid_columnconfigure(1, weight=1)
        main_container.grid_columnconfigure(2, weight=1)
        
        # ─────────────────────────────────────────
        # COLUNA 1: Scripts (esquerda)
        # ─────────────────────────────────────────
        col1 = tk.Frame(main_container, bg=COLORS["bg_primary"])
        col1.grid(row=0, column=0, sticky="nsew", padx=(0, 15))
        col1.grid_rowconfigure(1, weight=1)
        
        title1 = tk.Label(col1, text="📋 SCRIPTS", font=("Segoe UI", 13, "bold"),
                         bg=COLORS["bg_primary"], fg=COLORS["accent"])
        title1.pack(anchor=tk.W, pady=(0, 12))
        
        # Frame pra listbox
        list_frame = tk.Frame(col1, bg=COLORS["bg_secondary"], relief=tk.FLAT)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(8, 0))
        
        self.listbox = tk.Listbox(
            list_frame,
            yscrollcommand=scrollbar.set,
            bg=COLORS["bg_secondary"],
            fg=COLORS["text_primary"],
            font=("Segoe UI", 10),
            highlightthickness=0,
            borderwidth=0,
            selectmode=tk.SINGLE,
            activestyle='none'
        )
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=8, pady=8)
        scrollbar.config(command=self.listbox.yview)
        self.listbox.bind('<<ListboxSelect>>', self.on_script_select)
        
        # ─────────────────────────────────────────
        # COLUNA 2: Info + Botões (meio)
        # ─────────────────────────────────────────
        col2 = tk.Frame(main_container, bg=COLORS["bg_primary"])
        col2.grid(row=0, column=1, sticky="nsew", padx=(0, 15))
        col2.grid_rowconfigure(1, weight=1)
        
        title2 = tk.Label(col2, text="ℹ️ INFORMAÇÕES", font=("Segoe UI", 13, "bold"),
                         bg=COLORS["bg_primary"], fg=COLORS["accent"])
        title2.pack(anchor=tk.W, pady=(0, 12))
        
        info_frame = tk.Frame(col2, bg=COLORS["bg_secondary"], relief=tk.FLAT)
        info_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 15))
        
        self.info_text = scrolledtext.ScrolledText(
            info_frame,
            height=12,
            bg=COLORS["bg_tertiary"],
            fg=COLORS["text_secondary"],
            font=("Segoe UI", 9),
            wrap=tk.WORD,
            state=tk.DISABLED,
            insertbackground=COLORS["accent"],
            borderwidth=0
        )
        self.info_text.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        
        # Botões principais
        buttons_frame = tk.Frame(col2, bg=COLORS["bg_primary"])
        buttons_frame.pack(fill=tk.X)
        
        self.run_btn = tk.Button(
            buttons_frame,
            text="▶️  EXECUTAR",
            command=self.run_script,
            bg=COLORS["success"],
            fg=COLORS["text_primary"],
            font=("Segoe UI", 11, "bold"),
            padx=15,
            pady=10,
            border=0,
            cursor="hand2",
            activebackground=COLORS["accent"]
        )
        self.run_btn.pack(fill=tk.X, pady=(0, 8))
        
        self.stop_btn = tk.Button(
            buttons_frame,
            text="⏹️  PARAR",
            command=self.stop_script,
            bg=COLORS["danger"],
            fg=COLORS["text_primary"],
            font=("Segoe UI", 11, "bold"),
            padx=15,
            pady=10,
            border=0,
            cursor="hand2",
            state=tk.DISABLED,
            activebackground=COLORS["accent"]
        )
        self.stop_btn.pack(fill=tk.X, pady=(0, 8))
        
        # ─────────────────────────────────────────
        # COLUNA 3: Dashboard (direita)
        # ─────────────────────────────────────────
        col3 = tk.Frame(main_container, bg=COLORS["bg_primary"])
        col3.grid(row=0, column=2, sticky="nsew")
        col3.grid_rowconfigure(0, weight=1)
        
        dashboard_btn = tk.Button(
            col3,
            text="📊\n\nABRIR\nDASHBOARD",
            command=self.open_dashboard,
            bg=COLORS["accent"],
            fg=COLORS["text_primary"],
            font=("Segoe UI", 12, "bold"),
            padx=20,
            pady=25,
            border=0,
            cursor="hand2",
            activebackground=COLORS["accent_hover"]
        )
        dashboard_btn.pack(fill=tk.BOTH, expand=True)
        
        # ═══════════════════════════════════════════════════════════
        # OUTPUT (rodapé)
        # ═══════════════════════════════════════════════════════════
        output_title = tk.Label(self.root, text="📤 OUTPUT", font=("Segoe UI", 13, "bold"),
                               bg=COLORS["bg_primary"], fg=COLORS["accent"])
        output_title.pack(anchor=tk.W, padx=20, pady=(10, 8))
        
        output_frame = tk.Frame(self.root, bg=COLORS["bg_secondary"], relief=tk.FLAT)
        output_frame.pack(fill=tk.BOTH, expand=False, padx=20, pady=(0, 15), ipady=8)
        
        scrollbar = ttk.Scrollbar(output_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(8, 0))
        
        self.output_text = scrolledtext.ScrolledText(
            output_frame,
            height=8,
            bg=COLORS["bg_tertiary"],
            fg=COLORS["success"],
            font=("Courier New", 9),
            yscrollcommand=scrollbar.set,
            insertbackground=COLORS["accent"],
            borderwidth=0
        )
        self.output_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=8, pady=0)
        scrollbar.config(command=self.output_text.yview)
        
        # Botão clear
        clear_btn = tk.Button(
            self.root,
            text="🗑️ Limpar Output",
            command=lambda: self.output_text.delete(1.0, tk.END),
            bg=COLORS["bg_secondary"],
            fg=COLORS["text_secondary"],
            font=("Segoe UI", 9),
            padx=12,
            pady=6,
            border=0,
            cursor="hand2"
        )
        clear_btn.pack(pady=(0, 10))
        
    def load_scripts(self):
        """Carregar scripts disponíveis"""
        scripts = [
            ("🍽️ Auto Unfollow", "followers_manager.py", "Faz unfollow automático de usuários"),
            ("🎯 Treino Follower", "workout_follower.py", "Segue usuários que fazem treinos similares"),
            ("🤖 Hunter Engine (IA)", "hunter_engine.py", "Busca e comenta treinos com IA"),
            ("🎞️ Workout Creator", "workout_creator.py", "Importa treinos para sua conta"),
            ("📊 Workouts Manager", "workouts_manager.py", "Gerencia seus treinos"),
            ("👤 Profile Follower", "profile_follower.py", "Segue seguidores de um perfil"),
            ("🖼️ Avatar Sync", "avatar_sync.py", "Sincroniza avatares de usuários"),
        ]
        
        self.scripts = {}
        for i, (name, script, desc) in enumerate(scripts):
            self.listbox.insert(i, name)
            self.scripts[name] = {
                "script": script,
                "desc": desc,
                "path": SCRIPTS_DIR / script
            }
    
    def on_script_select(self, event):
        """Quando seleciona um script"""
        if not self.listbox.curselection():
            return
        
        script_name = self.listbox.get(self.listbox.curselection())
        info = self.scripts[script_name]
        
        # Mostrar informações
        self.info_text.config(state=tk.NORMAL)
        self.info_text.delete(1.0, tk.END)
        self.info_text.insert(tk.END, f"Nome: {script_name}\n\n")
        self.info_text.insert(tk.END, f"Script: {info['script']}\n\n")
        self.info_text.insert(tk.END, f"Descrição:\n{info['desc']}")
        self.info_text.config(state=tk.DISABLED)
    
    def log_output(self, message):
        """Adicionar mensagem ao output"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.output_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.output_text.see(tk.END)
        self.root.update()
    
    def run_script(self):
        """Executar script selecionado"""
        if not self.listbox.curselection():
            messagebox.showwarning("Erro", "Selecione um script!")
            return
        
        script_name = self.listbox.get(self.listbox.curselection())
        script_path = self.scripts[script_name]["path"]
        
        if not script_path.exists():
            messagebox.showerror("Erro", f"Script não encontrado: {script_path}")
            return
        
        # Iniciar thread pra não congelar GUI
        thread = threading.Thread(target=self._run_in_thread, args=(script_path, script_name))
        thread.daemon = True
        thread.start()
    
    def _run_in_thread(self, script_path, script_name):
        """Rodar script em thread"""
        self.is_running = True
        self.run_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.status_label.config(text="Status: Executando...", foreground="#fbbf24")
        
        self.log_output(f"▶️ Iniciando: {script_name}")
        self.log_output(f"📍 Caminho: {script_path}\n")
        
        try:
            # Usar o python do venv
            python_exe = ROOT / ".venv" / "Scripts" / "python.exe"
            
            self.current_process = subprocess.Popen(
                [str(VENV_PYTHON), str(script_path)],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                cwd=str(ROOT),
                bufsize=1
            )
            
            # Ler output em tempo real
            for line in self.current_process.stdout:
                if not self.is_running:
                    break
                self.log_output(line.rstrip())
            
            self.current_process.wait()
            exit_code = self.current_process.returncode
            
            if self.is_running:
                self.log_output(f"\n✅ Script finalizado (exit code: {exit_code})")
            else:
                self.log_output(f"\n⏹️ Script interrompido pelo usuário")
                
        except Exception as e:
            self.log_output(f"❌ ERRO: {e}")
        
        finally:
            self.is_running = False
            self.run_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)
            self.status_label.config(text="Status: Pronto", foreground="#4ade80")
            self.current_process = None
    
    def stop_script(self):
        """Parar script em execução"""
        if self.current_process:
            self.current_process.terminate()
            self.is_running = False
            self.log_output("\n[!] Parando script...")
    
    def open_dashboard(self):
        """Abrir dashboard em nova thread"""
        thread = threading.Thread(target=self._open_dashboard_thread)
        thread.daemon = True
        thread.start()
    
    def _open_dashboard_thread(self):
        """Thread pra abrir dashboard sem congelar GUI"""
        try:
            webbrowser.open("http://localhost:3005")
            self.log_output("✅ Dashboard Next.js aberto no navegador!")
        except Exception as e:
            self.log_output(f"❌ Erro ao abrir dashboard: {e}")

def main():
    root = tk.Tk()
    app = HevyLauncher(root)
    root.mainloop()

if __name__ == "__main__":
    main()

import os
import json
import webbrowser
from datetime import datetime

class ReportGenerator:
    def __init__(self):
        self.output_dir = "output"
        self.template_dir = "templates"
        self.css_file = os.path.join(self.template_dir, "report_style.css")
        os.makedirs(self.output_dir, exist_ok=True)

    def _get_css_content(self):
        if os.path.exists(self.css_file):
            with open(self.css_file, "r") as f:
                return f.read()
        return ""

    def generate(self, actions, stats=None):
        """
        Gera um relatório HTML baseado nas ações e estatísticas fornecidas.
        actions: lista de dicts {type, user, status, time}
        stats: dict {total_unfollows, total_follows, etc}
        """
        now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        css_content = self._get_css_content()
        
        # Default stats if none provided
        if not stats:
            stats = {
                "total_actions": len(actions),
                "success_rate": "100%",
                "session_time": "N/A"
            }

        rows_html = ""
        for act in actions:
            type_class = f"action-{act.get('type', '').lower()}"
            badge_class = "badge-success" if act.get('status') == 'success' else "badge-error"
            
            rows_html += f"""
            <tr>
                <td><span class="action-type {type_class}">{act.get('type', 'ACTION')}</span></td>
                <td><a href="https://hevy.com/user/{act.get('user')}" target="_blank" class="user-handle">@{act.get('user')}</a></td>
                <td><span class="badge {badge_class}">{act.get('status', 'OK')}</span></td>
                <td><span class="timestamp">{act.get('time', '')}</span></td>
            </tr>
            """

        html_content = f"""
<!DOCTYPE html>
<html lang="pt-br">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Hevy Agent - Diário de Bordo</title>
    <style>
        {css_content}
    </style>
</head>
<body>
    <header>
        <h1>Hevy Agent</h1>
        <div class="subtitle">Diário de Bordo — {now}</div>
    </header>

    <main>
        <section class="stats-grid">
            <div class="stat-card">
                <span class="stat-value">{stats.get('total_actions', 0)}</span>
                <span class="stat-label">Ações Realizadas</span>
            </div>
            <div class="stat-card">
                <span class="stat-value">{stats.get('success_rate', '100%')}</span>
                <span class="stat-label">Taxa de Sucesso</span>
            </div>
            <div class="stat-card">
                <span class="stat-value">{stats.get('session_time', 'N/A')}</span>
                <span class="stat-label">Duração da Sessão</span>
            </div>
        </section>

        <section class="activity-section">
            <h2>Atividades Recentes</h2>
            <table class="action-table">
                <thead>
                    <tr>
                        <th>Tipo</th>
                        <th>Usuário</th>
                        <th>Status</th>
                        <th>Horário</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html}
                </tbody>
            </table>
        </section>
    </main>

    <footer>
        Hevy Agent • Relatório gerado automaticamente • {now}
    </footer>
</body>
</html>
        """
        
        report_path = os.path.join(self.output_dir, "report.html")
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(html_content)
        
        print(f"[OK] Relatorio gerado em: {report_path}")
        return report_path

def test_report():
    gen = ReportGenerator()
    fake_actions = [
        {"type": "UNFOLLOW", "user": "maromba_fake", "status": "success", "time": "14:20:01"},
        {"type": "FOLLOW", "user": "coach_bruto", "status": "success", "time": "14:21:05"},
        {"type": "UNFOLLOW", "user": "frango_desistente", "status": "error", "time": "14:22:10"},
        {"type": "WORKOUT", "user": "treino_insano", "status": "success", "time": "14:25:30"},
    ]
    path = gen.generate(fake_actions)
    
    # Tenta abrir o navegador (pode não funcionar no ambiente do agente, mas o arquivo será criado)
    try:
        webbrowser.open('file://' + os.path.realpath(path))
    except OSError as e:
        print(f"Aviso: Não foi possível abrir navegador: {e}")

if __name__ == "__main__":
    test_report()

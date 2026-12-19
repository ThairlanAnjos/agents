// popup.js - Popup da extensão Hevy Agent (v3.1.0)
// Mostra status e permite iniciar serviços com um clique

const elements = {
    statusBox: document.getElementById("statusBox"),
    statusText: document.getElementById("statusText"),
    serverStatus: document.getElementById("serverStatus"),
    dashboardStatus: document.getElementById("dashboardStatus"),
    serverDot: document.getElementById("serverDot"),
    dashboardDot: document.getElementById("dashboardDot"),
    startBtn: document.getElementById("startBtn"),
    navBtns: document.querySelectorAll(".nav-btn"),
    actionBtns: document.querySelectorAll(".action-btn"),
    executionSection: document.getElementById("executionSection"),
    executionList: document.getElementById("executionList"),
    tabBtns: document.querySelectorAll(".tab-btn"),
    tabContents: document.querySelectorAll(".tab-content")
};

let activeDashboardUrl = "http://localhost:3005";

// Nomes amigáveis para os scripts rodando
const scriptNames = {
    "hunter_engine": "Hunter Engine",
    "followers_manager": "Smart Clean",
    "sync_followers": "Ajustar Seguidores",
    "avatar_sync": "Sync Fotos",
    "self_healing": "Self Healing"
};

// Verificar status ao abrir popup
document.addEventListener("DOMContentLoaded", () => {
    // Configurar as abas
    elements.tabBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            const targetId = btn.getAttribute("data-tab");
            
            // Remover active de todos os botões e conteúdos
            elements.tabBtns.forEach(b => b.classList.remove("active"));
            elements.tabContents.forEach(c => c.classList.remove("active"));
            
            // Adicionar active no botão clicado e no conteúdo alvo
            btn.classList.add("active");
            document.getElementById(targetId).classList.add("active");
        });
    });

    // Atualizar URLs dinâmicas dos botões de navegação
    chrome.runtime.sendMessage({ action: "getUrls" }, (response) => {
        if (response && response.dashboard) {
            activeDashboardUrl = response.dashboard;
            elements.navBtns.forEach(btn => {
                let currentUrl = btn.getAttribute("data-url");
                if (currentUrl && currentUrl.includes("http://localhost:3005")) {
                    btn.setAttribute("data-url", currentUrl.replace("http://localhost:3005", activeDashboardUrl));
                }
            });
        }
    });
    checkStatus();
    checkRunningScripts();
});

// Listeners dos botões
elements.startBtn.addEventListener("click", initializeServices);

elements.navBtns.forEach(btn => {
    btn.addEventListener("click", () => {
        const url = btn.getAttribute("data-url");
        if (url) {
            chrome.tabs.create({ url });
        }
    });
});

elements.actionBtns.forEach(btn => {
    btn.addEventListener("click", () => {
        const action = btn.getAttribute("data-action");
        if (!action) return;
        
        const originalHtml = btn.innerHTML;
        
        btn.disabled = true;
        btn.innerHTML = `<svg class="loading" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="animation: spin 1s linear infinite;"><path d="M21 12a9 9 0 1 1-6.219-8.56"/></svg> Iniciando...`;
        
        chrome.runtime.sendMessage({ action: "triggerScript", scriptName: action }, (response) => {
            if (chrome.runtime.lastError || !response || !response.success) {
                btn.innerHTML = `❌ Erro`;
            } else {
                btn.innerHTML = `✅ Iniciado!`;
                setTimeout(checkRunningScripts, 1000); // Força atualização imediata
            }
            setTimeout(() => {
                btn.disabled = false;
                btn.innerHTML = originalHtml;
            }, 3000);
        });
    });
});

async function checkRunningScripts() {
    chrome.runtime.sendMessage({ action: "getRunningStatus" }, (response) => {
        if (!response || !response.running || response.running.length === 0) {
            if (elements.executionSection) elements.executionSection.style.display = "none";
            return;
        }

        if (elements.executionSection) elements.executionSection.style.display = "flex";
        
        const runningHtml = response.running.map(script => {
            const name = scriptNames[script] || script;
            return `<div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;">
                <svg class="loading" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="width: 14px; height: 14px; animation: spin 1s linear infinite; color: var(--success);"><path d="M21 12a9 9 0 1 1-6.219-8.56"/></svg>
                <span style="font-size: 12px; font-weight: 600;">${name}</span>
            </div>`;
        }).join('');
        
        if (elements.executionList) elements.executionList.innerHTML = runningHtml;
    });
}

async function checkStatus() {
    console.log("🔍 Verificando status via background...");

    chrome.runtime.sendMessage({ action: "checkStatus" }, (response) => {
        if (chrome.runtime.lastError) {
            console.error("Erro ao contatar background:", chrome.runtime.lastError);
            updateStatusUI(false, false);
            return;
        }

        if (response) {
            updateStatusUI(response.server, response.dashboard);
        } else {
            updateStatusUI(false, false);
        }
    });
}

async function isServerOnline() {
    return new Promise(resolve => {
        chrome.runtime.sendMessage({ action: "checkStatus" }, (response) => {
            if (chrome.runtime.lastError || !response) resolve(false);
            else resolve(response.server);
        });
    });
}

async function isDashboardOnline() {
    return new Promise(resolve => {
        chrome.runtime.sendMessage({ action: "checkStatus" }, (response) => {
            if (chrome.runtime.lastError || !response) resolve(false);
            else resolve(response.dashboard);
        });
    });
}

function updateStatusUI(serverOnline, dashboardOnline) {
    const statusBox = elements.statusBox;
    const startBtnSpan = elements.startBtn.querySelector("span");

    if (serverOnline && dashboardOnline) {
        statusBox.classList.add("online");
        statusBox.classList.remove("offline");
        elements.statusText.textContent = "Online";
        elements.serverStatus.textContent = "online";
        elements.serverDot.className = "dot-indicator online";
        elements.dashboardStatus.textContent = "online";
        elements.dashboardDot.className = "dot-indicator online";
        elements.startBtn.disabled = true;
        startBtnSpan.textContent = "Serviços Ativos";
    } else if (serverOnline) {
        statusBox.classList.remove("offline");
        statusBox.classList.add("online");
        elements.statusText.textContent = "Online";
        elements.serverStatus.textContent = "online";
        elements.serverDot.className = "dot-indicator online";
        elements.dashboardStatus.textContent = "carregando...";
        elements.dashboardDot.className = "dot-indicator offline";
        elements.startBtn.disabled = true;
        startBtnSpan.textContent = "Serviços Ativos";
    } else {
        statusBox.classList.add("offline");
        statusBox.classList.remove("online");
        elements.statusText.textContent = "Offline";
        elements.serverStatus.textContent = "offline";
        elements.serverDot.className = "dot-indicator offline";
        elements.dashboardStatus.textContent = "offline";
        elements.dashboardDot.className = "dot-indicator offline";
        elements.startBtn.disabled = false;
        startBtnSpan.textContent = "Iniciar Serviços";
    }
}

async function initializeServices() {
    console.log("🚀 Iniciando serviços...");

    const startBtnSpan = elements.startBtn.querySelector("span");
    elements.startBtn.disabled = true;
    startBtnSpan.textContent = "Iniciando...";

    // Enviar para background.js iniciar serviços via Native Messaging
    chrome.runtime.sendMessage(
        { action: "startServices" },
        (response) => {
            console.log("📨 Resposta do background:", response);

            if (chrome.runtime.lastError) {
                showError("Erro de comunicação com o background");
                return;
            }

            if (response?.success) {
                startBtnSpan.textContent = "Iniciado!";

                // Verificar status real após 2s
                setTimeout(() => {
                    checkStatus();
                }, 2000);

                // Auto abrir dashboard depois de 5s
                setTimeout(() => {
                    isDashboardOnline().then(online => {
                        if (online) {
                            chrome.tabs.create({ url: activeDashboardUrl });
                        }
                    });
                }, 5000);
            } else {
                showError(response?.message || "Erro desconhecido");
            }
        }
    );

    // Polling de status enquanto aguarda
    let attempts = 0;
    const maxAttempts = 30; // 15s
    const checkInterval = setInterval(async () => {
        attempts++;
        let serverOnline = await isServerOnline();
        if (serverOnline || attempts >= maxAttempts) {
            clearInterval(checkInterval);
            checkStatus();
        }
    }, 500);
}

function showError(message) {
    elements.startBtn.disabled = false;
    elements.startBtn.querySelector("span").textContent = "Erro";
    elements.statusText.textContent = "⚠️ " + message;

    setTimeout(() => {
        elements.startBtn.querySelector("span").textContent = "Iniciar Serviços";
        checkStatus();
    }, 4000);
}

// Verificar status a cada 5 segundos enquanto popup está aberto
setInterval(checkStatus, 5000);
setInterval(checkRunningScripts, 2000);
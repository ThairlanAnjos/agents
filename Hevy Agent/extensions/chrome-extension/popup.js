// popup.js - Popup minimalista da extensão Hevy Agent (v3.3.0)
// Apenas Status + ícone de Configurações (Nuvem)

const elements = {
    headerSubtitle: document.getElementById("headerSubtitle"),
    settingsToggleBtn: document.getElementById("settingsToggleBtn"),
    viewStatus: document.getElementById("viewStatus"),
    viewSettings: document.getElementById("viewSettings"),
    statusBox: document.getElementById("statusBox"),
    statusText: document.getElementById("statusText"),
    serverStatus: document.getElementById("serverStatus"),
    dashboardStatus: document.getElementById("dashboardStatus"),
    serverDot: document.getElementById("serverDot"),
    dashboardDot: document.getElementById("dashboardDot"),
    startBtn: document.getElementById("startBtn"),
    openHevyBtn: document.getElementById("openHevyBtn"),
    executionSection: document.getElementById("executionSection"),
    executionList: document.getElementById("executionList"),
    cloudUrlInput: document.getElementById("cloudUrlInput"),
    cloudSecretInput: document.getElementById("cloudSecretInput"),
    saveCloudBtn: document.getElementById("saveCloudBtn"),
    resetLocalBtn: document.getElementById("resetLocalBtn"),
    cloudFeedback: document.getElementById("cloudFeedback"),
    footerModeInfo: document.getElementById("footerModeInfo"),
};

let isCloudMode = false;
let showingSettings = false;

const scriptNames = {
    hunter_engine: "Hunter Engine",
    smart_clean: "Smart Clean",
    followers_manager: "Smart Clean",
    sync_followers: "Auto Cura",
    avatar_sync: "Sync Fotos",
    self_healing: "Auto Cura",
    shapelist_sync: "Shapelist Sync",
    engagement_sync: "Engajamento",
};

function setSettingsView(open) {
    showingSettings = open;
    elements.viewStatus.classList.toggle("active", !open);
    elements.viewSettings.classList.toggle("active", open);
    elements.settingsToggleBtn.classList.toggle("active", open);
    elements.headerSubtitle.textContent = open ? "Configurações · Nuvem" : "Status da Conexão";
}

function showCloudFeedback(msg, isError) {
    elements.cloudFeedback.textContent = msg;
    elements.cloudFeedback.className = isError ? "cloud-feedback error" : "cloud-feedback";
    elements.cloudFeedback.style.display = "block";
}

document.addEventListener("DOMContentLoaded", () => {
    elements.settingsToggleBtn.addEventListener("click", () => {
        setSettingsView(!showingSettings);
    });

    elements.startBtn.addEventListener("click", handlePrimaryAction);

    elements.openHevyBtn.addEventListener("click", () => {
        chrome.tabs.create({ url: "https://hevy.com/" });
    });

    chrome.runtime.sendMessage({ action: "getCloudConfig" }, (cfg) => {
        if (cfg) {
            elements.cloudUrlInput.value = cfg.cloudBaseUrl || "";
            elements.cloudSecretInput.value = cfg.extensionSecret || "";
        }
    });

    elements.saveCloudBtn.addEventListener("click", () => {
        const url = elements.cloudUrlInput.value.trim();
        const secret = elements.cloudSecretInput.value.trim();
        if (url && !url.startsWith("https://") && !url.startsWith("http://")) {
            showCloudFeedback("Informe a URL completa com https://", true);
            return;
        }
        elements.saveCloudBtn.disabled = true;
        elements.saveCloudBtn.textContent = "Conectando...";
        chrome.runtime.sendMessage(
            { action: "saveCloudConfig", cloudBaseUrl: url, extensionSecret: secret },
            (res) => {
                elements.saveCloudBtn.disabled = false;
                elements.saveCloudBtn.textContent = "Salvar e Conectar";
                if (res && res.online) {
                    showCloudFeedback(
                        res.isCloud
                            ? "Conectado ao Life OS! Token sincronizado."
                            : "Conectado ao modo local.",
                        false
                    );
                } else {
                    showCloudFeedback("Salvo, mas não respondeu. Confira a URL e a chave.", true);
                }
                checkStatus();
            }
        );
    });

    elements.resetLocalBtn.addEventListener("click", () => {
        elements.cloudUrlInput.value = "";
        elements.cloudSecretInput.value = "";
        chrome.runtime.sendMessage(
            { action: "saveCloudConfig", cloudBaseUrl: "", extensionSecret: "" },
            () => {
                showCloudFeedback("Modo Local restaurado (Porta 7432).", false);
                checkStatus();
            }
        );
    });

    checkStatus();
    checkRunningScripts();
});

function checkRunningScripts() {
    chrome.runtime.sendMessage({ action: "getRunningStatus" }, (response) => {
        if (chrome.runtime.lastError || !response || !response.running || response.running.length === 0) {
            elements.executionSection.style.display = "none";
            return;
        }
        elements.executionSection.style.display = "flex";
        elements.executionList.innerHTML = response.running
            .map((script) => {
                const name = scriptNames[script] || script;
                return `<div style="display:flex;align-items:center;gap:8px;margin-bottom:4px;">
                    <svg class="loading" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width:13px;height:13px;animation:spin 1s linear infinite;"><path d="M21 12a9 9 0 1 1-6.219-8.56"/></svg>
                    <span style="font-size:12px;font-weight:500;">${name}</span>
                </div>`;
            })
            .join("");
    });
}

function checkStatus() {
    chrome.runtime.sendMessage({ action: "checkStatus" }, (response) => {
        if (chrome.runtime.lastError || !response) {
            updateStatusUI(false, false);
            return;
        }
        isCloudMode = Boolean(response.isCloud);
        elements.footerModeInfo.textContent = isCloudMode
            ? "v3.3.0 · Nuvem (Life OS)"
            : "v3.3.0 · Local (Porta 7432)";
        updateStatusUI(response.server, response.dashboard);
    });
}

function updateStatusUI(serverOnline, dashboardOnline) {
    const startBtnSpan = elements.startBtn.querySelector("span");
    elements.statusBox.classList.toggle("online", serverOnline);
    elements.statusBox.classList.toggle("offline", !serverOnline);
    elements.statusText.textContent = serverOnline ? "Online" : "Offline";
    elements.serverStatus.textContent = serverOnline ? "online" : "offline";
    elements.serverDot.className = `dot-indicator ${serverOnline ? "online" : "offline"}`;
    elements.dashboardStatus.textContent = dashboardOnline ? "online" : "offline";
    elements.dashboardDot.className = `dot-indicator ${dashboardOnline ? "online" : "offline"}`;

    if (isCloudMode) {
        elements.startBtn.disabled = false;
        startBtnSpan.textContent = "Renovar Token Agora";
    } else if (serverOnline) {
        elements.startBtn.disabled = false;
        startBtnSpan.textContent = "Renovar Token Agora";
    } else {
        elements.startBtn.disabled = false;
        startBtnSpan.textContent = "Iniciar Serviços Locais";
    }
}

function handlePrimaryAction() {
    const startBtnSpan = elements.startBtn.querySelector("span");
    if (isCloudMode || elements.statusBox.classList.contains("online")) {
        elements.startBtn.disabled = true;
        startBtnSpan.textContent = "Sincronizando...";
        chrome.runtime.sendMessage({ action: "forceSyncSession" }, (res) => {
            startBtnSpan.textContent = res?.ok ? "Token Atualizado!" : "Abra hevy.com logado";
            setTimeout(() => {
                elements.startBtn.disabled = false;
                startBtnSpan.textContent = "Renovar Token Agora";
            }, 2500);
        });
        return;
    }

    elements.startBtn.disabled = true;
    startBtnSpan.textContent = "Iniciando...";
    chrome.runtime.sendMessage({ action: "startServices" }, (response) => {
        if (chrome.runtime.lastError || !response?.success) {
            startBtnSpan.textContent = "Erro ao iniciar";
            setTimeout(() => {
                elements.startBtn.disabled = false;
                checkStatus();
            }, 2500);
            return;
        }
        startBtnSpan.textContent = "Iniciado!";
        setTimeout(() => checkStatus(), 2000);
    });
}

setInterval(checkStatus, 5000);
setInterval(checkRunningScripts, 3000);

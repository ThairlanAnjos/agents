// background.js - Service Worker da extensão Hevy Agent com Autodiscovery
// Gerencia o ciclo de vida dos serviços locais e descobre a porta ativa.

const POSSIBLE_PORTS = [7432, 7433, 8000];
const DASHBOARD_PORTS = [3005, 3000, 8501];
const NATIVE_HOST = "com.hevy_agent.launcher";

let activeServerUrl = "http://localhost:7432";
let activeDashboardUrl = "http://localhost:3005";
let cloudBaseUrl = ""; // Ex.: "https://seu-life-os.vercel.app" (configurável via chrome.storage.local)
let extensionSecret = ""; // Deve bater com HEVY_EXTENSION_SECRET na Vercel

async function loadCloudConfig() {
    try {
        const synced = chrome.storage.sync
            ? await chrome.storage.sync.get(["cloudBaseUrl", "extensionSecret"])
            : {};
        const local = await chrome.storage.local.get(["cloudBaseUrl", "extensionSecret"]);
        const rawUrl = synced.cloudBaseUrl || local.cloudBaseUrl || "";
        const rawSecret = synced.extensionSecret || local.extensionSecret || "";
        cloudBaseUrl = rawUrl.trim().replace(/\/+$/, "");
        extensionSecret = rawSecret.trim();
    } catch (e) {}
}

async function saveCloudConfig(url, secret) {
    cloudBaseUrl = (url || "").trim().replace(/\/+$/, "");
    extensionSecret = (secret || "").trim();
    const data = { cloudBaseUrl, extensionSecret };
    try {
        await chrome.storage.local.set(data);
        if (chrome.storage.sync) {
            await chrome.storage.sync.set(data);
        }
    } catch (e) {}
    lastSyncedToken = null;
    await discoverServices();
    const online = await isServerOnline();
    if (online) {
        await syncSessionFromCookies();
    }
    return { ok: true, online, isCloud: Boolean(cloudBaseUrl), serverUrl: activeServerUrl, dashboardUrl: activeDashboardUrl };
}

function getApiBase() {
    return cloudBaseUrl ? `${cloudBaseUrl}/api/hevy` : `${activeServerUrl}/api`;
}

function getApiHeaders(extra = {}) {
    const h = { "Content-Type": "application/json", ...extra };
    if (cloudBaseUrl && extensionSecret) {
        h["x-hevy-extension-key"] = extensionSecret;
    }
    return h;
}

console.log("🚀 Background Service Worker iniciado com Autodiscovery");

// Habilitar a abertura do Side Panel ao clicar no ícone da extensão (Padrão Chrome)
if (chrome.sidePanel && chrome.sidePanel.setPanelBehavior) {
    chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true }).catch((error) => console.error(error));
}

// Fallback manual para Edge: se clicar no ícone, forçar a abertura do side panel
chrome.action.onClicked.addListener((tab) => {
    if (chrome.sidePanel && chrome.sidePanel.open) {
        chrome.sidePanel.open({ windowId: tab.windowId });
    }
});

// ─── DESCOBERTA DE PORTAS ────────────────────────────────────────────────────

async function discoverServices() {
    await loadCloudConfig();
    if (cloudBaseUrl) {
        activeServerUrl = cloudBaseUrl;
        activeDashboardUrl = `${cloudBaseUrl}/agents/hevy`;
        return;
    }
    // 1. Descobrir Servidor API
    for (const port of POSSIBLE_PORTS) {
        try {
            const url = `http://localhost:${port}`;
            const res = await fetch(`${url}/health`, { signal: AbortSignal.timeout(1000) });
            if (res.ok) {
                activeServerUrl = url;
                console.log(`✅ Servidor API encontrado em: ${activeServerUrl}`);
                break;
            }
        } catch (e) {}
    }

    // 2. Descobrir Dashboard (Next.js ou Streamlit)
    for (const port of DASHBOARD_PORTS) {
        try {
            const url = `http://localhost:${port}`;
            // Testa health do Streamlit ou apenas o root do Next.js
            const res = await fetch(`${url}`, { method: 'HEAD', signal: AbortSignal.timeout(1000) });
            if (res.ok) {
                activeDashboardUrl = url;
                console.log(`✅ Dashboard encontrado em: ${activeDashboardUrl}`);
                break;
            }
        } catch (e) {}
    }
}

// ─── LISTENER DE MENSAGENS ───────────────────────────────────────────────────

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    if (message.action === "startServices") {
        handleStartServices().then(sendResponse);
        return true;
    }
    if (message.action === "checkStatus") {
        handleCheckStatus().then(sendResponse);
        return true;
    }
    if (message.action === "getServerUrl") {
        sendResponse({ url: activeServerUrl });
        return true;
    }
    if (message.action === "getUrls") {
        sendResponse({ server: activeServerUrl, dashboard: activeDashboardUrl });
        return true;
    }
    if (message.action === "triggerScript") {
        handleTriggerScript(message.scriptName).then(sendResponse);
        return true;
    }
    if (message.action === "getRunningStatus") {
        handleGetRunningStatus().then(sendResponse);
        return true;
    }
    if (message.action === "saveAvatar") {
        handleSaveAvatar(message).then(sendResponse);
        return true;
    }
    if (message.action === "fetchLists") {
        handleFetchLists().then(sendResponse);
        return true;
    }
    if (message.action === "postLists") {
        handlePostLists(message).then(sendResponse);
        return true;
    }
    if (message.action === "postSession") {
        handlePostSession(message).then(sendResponse);
        return true;
    }
    if (message.action === "getCloudConfig") {
        loadCloudConfig().then(() => sendResponse({ cloudBaseUrl, extensionSecret }));
        return true;
    }
    if (message.action === "saveCloudConfig") {
        saveCloudConfig(message.cloudBaseUrl, message.extensionSecret).then(sendResponse);
        return true;
    }
    if (message.action === "forceSyncSession") {
        lastSyncedToken = null;
        syncSessionFromCookies().then((ok) => sendResponse({ ok }));
        return true;
    }
});

let lastSyncedToken = null;

async function pushTokenToServer(token, source, extra = {}) {
    if (!activeServerUrl || !token || token.length <= 10) return false;
    if (token === lastSyncedToken) return true;
    try {
        const res = await fetch(`${getApiBase()}/session`, {
            method: "POST",
            headers: getApiHeaders(),
            body: JSON.stringify({ ...extra, token, source }),
            signal: AbortSignal.timeout(5000),
        });
        if (res.ok) {
            lastSyncedToken = token;
            console.log(`✅ Sessão sincronizada com API (${source})`);
            return true;
        }
    } catch (e) {}
    return false;
}

// Captura automática e em tempo real do header Authorization / auth-token enviado pelo Hevy Web
if (chrome.webRequest && chrome.webRequest.onSendHeaders) {
    chrome.webRequest.onSendHeaders.addListener(
        (details) => {
            if (!details.requestHeaders) return;
            for (const h of details.requestHeaders) {
                const name = (h.name || "").toLowerCase();
                const val = (h.value || "").trim();
                if (name === "authorization" && val.toLowerCase().startsWith("bearer ")) {
                    const tok = val.slice(7).trim();
                    if (tok.length > 10) {
                        pushTokenToServer(tok, "chrome_extension_webRequest");
                        return;
                    }
                }
                if (name === "auth-token" && val.length > 10) {
                    pushTokenToServer(val, "chrome_extension_auth_header");
                    return;
                }
            }
        },
        { urls: ["https://api.hevyapp.com/*"] },
        ["requestHeaders", "extraHeaders"]
    );
}

async function getHevyAccessTokenCookie() {
    try {
        const names = ["access-token", "auth-token", "token"];
        for (const name of names) {
            const direct = await chrome.cookies.get({ url: "https://hevy.com", name });
            if (direct && direct.value && direct.value.length > 10) return direct.value;
        }
        const all = await chrome.cookies.getAll({ domain: "hevy.com" });
        const hevyCookie = all.find(c => names.includes(c.name) && c.value && c.value.length > 10);
        return hevyCookie ? hevyCookie.value : null;
    } catch {
        return null;
    }
}

async function syncSessionFromCookies() {
    const cookieToken = await getHevyAccessTokenCookie();
    if (cookieToken) {
        return await pushTokenToServer(cookieToken, "chrome_extension_cookie");
    }
    return false;
}

async function handlePostSession(message) {
    if (!activeServerUrl) return { success: false };
    try {
        const payload = { ...(message.data || {}) };
        let source = payload.source || "chrome_extension";
        if (!payload.token || payload.token.length <= 10) {
            const cookieToken = await getHevyAccessTokenCookie();
            if (cookieToken) {
                payload.token = cookieToken;
                source = "chrome_extension_cookie";
            }
        }
        if (!payload.token || payload.token.length <= 10) {
            return { success: false, message: "Token ausente" };
        }
        const ok = await pushTokenToServer(payload.token, source, payload);
        return { success: ok };
    } catch (e) {
        return { success: false, message: e.message };
    }
}

async function handleFetchLists() {
    if (!activeServerUrl) return { success: false };
    try {
        const url = cloudBaseUrl ? `${getApiBase()}/lists` : `${activeServerUrl}/lists`;
        const res = await fetch(url, {
            headers: getApiHeaders(),
            signal: AbortSignal.timeout(5000),
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        data.success = true;
        return data;
    } catch (e) {
        return { success: false, message: e.message };
    }
}

async function handlePostLists(message) {
    if (!activeServerUrl) return { success: false };
    try {
        const url = cloudBaseUrl ? `${getApiBase()}/update` : `${activeServerUrl}/update`;
        const res = await fetch(url, {
            method: "POST",
            headers: getApiHeaders(),
            body: JSON.stringify(message.data),
            signal: AbortSignal.timeout(5000),
        });
        return { success: res.ok };
    } catch (e) {
        return { success: false, message: e.message };
    }
}

async function handleSaveAvatar(message) {
    if (!activeServerUrl) return { success: false, message: "Offline" };
    try {
        const res = await fetch(`${getApiBase()}/avatar`, {
            method: "POST",
            headers: getApiHeaders(),
            body: JSON.stringify({ username: message.username, avatar: message.avatar }),
            signal: AbortSignal.timeout(5000),
        });
        return { success: res.ok };
    } catch (e) {
        return { success: false, message: e.message };
    }
}

async function handleGetRunningStatus() {
    if (!activeServerUrl) return { running: [] };
    try {
        const res = await fetch(`${getApiBase()}/status/running`, {
            headers: getApiHeaders(),
            signal: AbortSignal.timeout(2500),
        });
        return await res.json();
    } catch(e) {
        return { running: [] };
    }
}

async function handleTriggerScript(scriptName) {
    if (!activeServerUrl) return { success: false, message: "Offline" };
    try {
        const cloudScriptMap = {
            followers_manager: "smart_clean",
            sync_followers: "self_healing",
        };
        const mappedScript = cloudBaseUrl ? (cloudScriptMap[scriptName] || scriptName) : scriptName;
        const url = cloudBaseUrl
            ? `${getApiBase()}/actions/trigger`
            : `${activeServerUrl}/api/actions/trigger/${scriptName}`;
        const res = await fetch(url, {
            method: "POST",
            headers: getApiHeaders(),
            body: JSON.stringify({ script: mappedScript }),
            signal: AbortSignal.timeout(8000),
        });
        return { success: res.ok };
    } catch (e) {
        return { success: false, message: e.message };
    }
}

async function handleStartServices() {
    await discoverServices();
    if (await isServerOnline()) {
        return { success: true, message: "Servidor já está online" };
    }
    // Tenta iniciar via Native Messaging (mantido como fallback do v3)
    try {
        const response = await sendNativeMessage({ action: "startServer" });
        if (response && response.success) {
            await sleep(2000);
            await discoverServices();
            return { success: true, message: "Serviços iniciados" };
        }
    } catch (e) {
        return { success: false, message: "Erro ao iniciar serviços locais." };
    }
}

async function handleCheckStatus() {
    await discoverServices();
    const server = await isServerOnline();
    return {
        server,
        dashboard: cloudBaseUrl ? server : true,
        serverUrl: activeServerUrl,
        dashboardUrl: activeDashboardUrl,
        isCloud: Boolean(cloudBaseUrl),
    };
}

async function isServerOnline() {
    try {
        const url = cloudBaseUrl ? `${getApiBase()}/health` : `${activeServerUrl}/health`;
        const res = await fetch(url, {
            headers: getApiHeaders(),
            signal: AbortSignal.timeout(3500),
        });
        return res.ok;
    } catch (e) { return false; }
}

function sendNativeMessage(message) {
    return new Promise((resolve, reject) => {
        chrome.runtime.sendNativeMessage(NATIVE_HOST, message, (r) => {
            if (chrome.runtime.lastError) reject(new Error(chrome.runtime.lastError.message));
            else resolve(r);
        });
    });
}

function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

// Monitorar conexão em tempo real
setInterval(async () => {
    const online = await isServerOnline();
    
    if (online) {
        // Atualizar badge com status
        chrome.action.setBadgeText({ text: "✓" });
        chrome.action.setBadgeBackgroundColor({ color: "#10b981" });
    } else {
        // Limpar badge
        chrome.action.setBadgeText({ text: "" });
    }
}, 5000);

// Loop de verificação
setInterval(discoverServices, 10000);
setInterval(syncSessionFromCookies, 30000);
discoverServices().then(syncSessionFromCookies);

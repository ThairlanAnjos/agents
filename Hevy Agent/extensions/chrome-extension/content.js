// content.js - Hevy Agent Visual v3.1
// Lê listas do servidor local Python (localhost:7432) — funciona em qualquer browser.

let SERVER = "http://localhost:7432"; // Default
const REFRESH_MS = 5000;

// ─── DESCOBERTA DE PORTA DINÂMICA ───────────────────────────────────────────

async function syncServerUrl() {
    return new Promise((resolve) => {
        chrome.runtime.sendMessage({ action: "getServerUrl" }, (response) => {
            if (response && response.url) {
                SERVER = response.url;
            }
            resolve(SERVER);
        });
    });
}

let lists = { whitelist: [], blacklist: [], frozen_list: {}, hunterlist: [], shapelist: [], saved_exercises: [] };
let serverOnline = false;

// ─── 0. PESCADOR DE SESSÃO ──────────────────────────────────────────────────

function injectFisher() {
    try {
        const accountDataRaw = localStorage.getItem('ACCOUNT_LOCAL_STORAGE_KEY');
        const followCountsRaw = localStorage.getItem('FOLLOW_COUNTS_STORAGE_KEY');
        let accountData = {};
        if (accountDataRaw) {
            accountData = JSON.parse(accountDataRaw);
        }
        const followCounts = followCountsRaw ? JSON.parse(followCountsRaw) : {};
        chrome.runtime.sendMessage({
            action: "postSession",
            data: {
                token: accountData.token || accountData.access_token || accountData.jwt || null,
                username: accountData.username || accountData.user?.username || null,
                user_id: accountData.id || accountData.user?.id || null,
                counts: followCounts,
                source: "chrome_extension_localStorage"
            }
        });
    } catch (e) {
        // fallback silencioso: background.js ainda tenta capturar via chrome.cookies
        chrome.runtime.sendMessage({ action: "postSession", data: {} });
    }
}

// ─── 1. INIT ─────────────────────────────────────────────────────────────────

// Carrega o cache local primeiro (resposta imediata), depois busca o servidor
chrome.storage.local.get(["whitelist", "blacklist", "frozen_list", "hunterlist", "shapelist", "saved_exercises"], async (cached) => {
    if (cached.whitelist)       lists.whitelist       = cached.whitelist;
    if (cached.blacklist)       lists.blacklist       = cached.blacklist;
    if (cached.frozen_list)     lists.frozen_list     = cached.frozen_list;
    if (cached.hunterlist)      lists.hunterlist      = cached.hunterlist;
    if (cached.shapelist)       lists.shapelist       = cached.shapelist;
    if (cached.saved_exercises) lists.saved_exercises = cached.saved_exercises;
    
    await syncServerUrl(); // Garante que temos a porta certa antes de tentar fetch
    
    initMutationObserver(); // Inicia a observação do DOM
    init();
    fetchFromServer();
    injectFisher(); // Pesca a sessão assim que possível
});

function init() {
    injectLucideIcons();
    applyVisuals();
    injectButtonsInTarget();
    injectExerciseSaveButton();
    createControlPanel();
    processProfileLinks();
}

// ─── ICON SYSTEM (LUCIDE) ───────────────────────────────────────────────────

function injectLucideIcons() {
    if (document.getElementById("hevy-lucide-icons")) return;
    const script = document.createElement("script");
    script.id = "hevy-lucide-icons";
    script.src = "https://unpkg.com/lucide@latest";
    script.onload = () => {
        if (window.lucide) window.lucide.createIcons();
    };
    (document.head || document.documentElement).appendChild(script);
}

// ─── 2. COMUNICAÇÃO COM O SERVIDOR ───────────────────────────────────────────

async function fetchFromServer() {
    try {
        const data = await new Promise(resolve => {
            chrome.runtime.sendMessage({ action: "fetchLists" }, resolve);
        });
        
        if (!data || !data.success) throw new Error("Erro ao buscar listas no background");

        lists.whitelist       = data.whitelist       || [];
        lists.blacklist       = data.blacklist       || [];
        lists.frozen_list     = data.frozen_list     || {};
        lists.hunterlist      = data.hunterlist      || [];
        lists.shapelist       = data.shapelist       || [];
        if (Array.isArray(data.saved_exercises)) {
            lists.saved_exercises = data.saved_exercises;
        }

        chrome.storage.local.set({
            whitelist:       lists.whitelist,
            blacklist:       lists.blacklist,
            frozen_list:     lists.frozen_list,
            hunterlist:      lists.hunterlist,
            shapelist:       lists.shapelist,
            saved_exercises: lists.saved_exercises
        });

        applyVisuals();
        updateServerStatus(true);
        checkProfileEffects(); // Neve e Preto/Branco dependendo do perfil
    } catch (e) {
        serverOnline = false;
        updateServerStatus(false);
        console.warn("[Hevy Agent] Servidor offline, usando cache local.", e.message);
    }
}

async function postToServer(updatedLists) {
    try {
        await new Promise(resolve => {
            chrome.runtime.sendMessage({ action: "postLists", data: updatedLists }, resolve);
        });
    } catch (e) {
        console.warn("[Hevy Agent] Não foi possível salvar no servidor:", e.message);
    }
}

// ─── TAGGING SYSTEM (PILLS & POPUP) ──────────────────────────────────────────



function processProfileLinks() {
    // 1. Text-only links (e.g. sidebars, mentions)
    // Só injeta se o texto visível do link for EXATAMENTE o username.
    const currentProfileUsername = window.location.pathname.match(/\/user\/([^\/\?#]+)/)?.[1]?.toLowerCase();
    const profileLinks = document.querySelectorAll('a[href*="/user/"]:not(.hevy-tag-processed)');
    
    profileLinks.forEach(link => {
        if (link.querySelector('img') || link.querySelector('svg')) return;
        
        const usernameMatch = link.getAttribute('href').match(/\/user\/([^\/\?#]+)/);
        if (!usernameMatch) return;
        
        const username = usernameMatch[1];
        
        // Pula links que apontam para o perfil atual
        if (currentProfileUsername && username.toLowerCase() === currentProfileUsername) return;

        // Só injeta se o texto visível do link for exatamente o username (ex: menções no feed)
        if (link.textContent.trim().toLowerCase() !== username.toLowerCase()) return;
        
        link.classList.add('hevy-tag-processed');
    });

    // 2. Feed Post Headers (h5 inside a link)
    const headerLinks = document.querySelectorAll('a[href*="/user/"]:not(.hevy-tag-processed-header)');
    headerLinks.forEach(link => {
        const h5 = link.querySelector('h5');
        if (!h5) return;
        
        const usernameMatch = link.getAttribute('href').match(/\/user\/([^\/\?#]+)/);
        if (!usernameMatch) return;
        const username = usernameMatch[1];
        
        // Ensure we are in a feed post header (h5 text matches username)
        if (h5.textContent.trim().toLowerCase() === username.toLowerCase()) {
            link.classList.add('hevy-tag-processed-header');
            
            if (!h5.classList.contains('hevy-tag-processed')) {
                h5.classList.add('hevy-tag-processed');
                h5.style.display = 'flex';
                h5.style.alignItems = 'center';
            }
        }
    });

    // 3. Profile Main Header (h2 or h4)
    const profileHeader = document.querySelector('h2:not(.hevy-tag-processed-profile), h4:not(.hevy-tag-processed-profile)');
    if (profileHeader && window.location.pathname.includes('/user/')) {
        const usernameMatch = window.location.pathname.match(/\/user\/([^\/\?#]+)/);
        if (usernameMatch) {
            const username = usernameMatch[1];
            if (profileHeader.textContent.trim().toLowerCase() === username.toLowerCase()) {
                profileHeader.classList.add('hevy-tag-processed-profile');
            }
        }
    }
}

// ─── 3. VISUAIS ──────────────────────────────────────────────────────────────

function applyVisuals() {
    // 1. Tags e bordas em links de perfil
    document.querySelectorAll('a[href^="/user/"]').forEach((link) => {
        const usernameMatch = link.getAttribute("href").match(/\/user\/([^\/]+)/);
        if (!usernameMatch) return;
        const username = usernameMatch[1].toLowerCase();

        link.classList.remove("hevy-agent-whitelist", "hevy-agent-blacklist", "hevy-agent-hunterlist", "hevy-agent-shapelist", "hevy-agent-frozenlist");
        if (lists.whitelist.includes(username))       link.classList.add("hevy-agent-whitelist");
        else if (lists.blacklist.includes(username))  link.classList.add("hevy-agent-blacklist");
        else if (lists.hunterlist.includes(username)) link.classList.add("hevy-agent-hunterlist");
        else if (lists.shapelist && lists.shapelist.includes(username)) link.classList.add("hevy-agent-shapelist");
        else if (username in lists.frozen_list)       link.classList.add("hevy-agent-frozenlist");

        // Injeta tag "Shape" (selo circular de verificação) logo após o nome se o usuário estiver na shapelist
        const isShape = lists.shapelist && lists.shapelist.includes(username);

        if (isShape) {
            // Evita injetar em avatares com imagem ou botões de ação
            if (!link.querySelector('img') && !link.closest('.hevy-agent-bio-actions')) {
                const h5 = link.querySelector('h5') || link.closest('h5');
                const hasTagInH5 = h5 && h5.querySelector('.hevy-agent-tag-shape');
                const hasTagAfterLink = link.nextElementSibling && link.nextElementSibling.classList.contains("hevy-agent-tag-shape");

                if (!hasTagInH5 && !hasTagAfterLink) {
                    const tag = document.createElement("span");
                    tag.className = "hevy-agent-tag-shape";
                    tag.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12.409 13.017A5 5 0 0 1 22 15c0 3.866-4 7-9 7-4.077 0-8.153-.82-10.371-2.462-.426-.316-.631-.832-.62-1.362C2.118 12.723 2.627 2 10 2a3 3 0 0 1 3 3 2 2 0 0 1-2 2c-1.105 0-1.64-.444-2-1"/><path d="M15 14a5 5 0 0 0-7.584 2"/><path d="M9.964 6.825C8.019 7.977 9.5 13 8 15"/></svg>`;
                    tag.title = `Abrir dossiê de @${username} no Hevy Agent`;
                    tag.onclick = (e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        window.open(`http://localhost:3005/lists?tab=shapelist&user=${encodeURIComponent(username)}`, '_blank');
                    };

                    if (h5) {
                        h5.insertAdjacentElement("beforeend", tag);
                    } else {
                        link.insertAdjacentElement("afterend", tag);
                    }
                }
            }
        }
    });

    // 2. Tag no cabeçalho principal do perfil (/user/<username>)
    const urlMatch = window.location.pathname.match(/\/user\/([^\/]+)/);
    if (urlMatch) {
        const currentProfile = urlMatch[1].toLowerCase();
        if (lists.shapelist && lists.shapelist.includes(currentProfile)) {
            const h2orH4 = document.querySelector('h2, h4');
            if (h2orH4 && !h2orH4.querySelector('.hevy-agent-tag-shape') && !h2orH4.closest('.hevy-agent-bio-actions')) {
                if (h2orH4.textContent.trim().toLowerCase().startsWith(currentProfile)) {
                    const tag = document.createElement("span");
                    tag.className = "hevy-agent-tag-shape";
                    tag.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12.409 13.017A5 5 0 0 1 22 15c0 3.866-4 7-9 7-4.077 0-8.153-.82-10.371-2.462-.426-.316-.631-.832-.62-1.362C2.118 12.723 2.627 2 10 2a3 3 0 0 1 3 3 2 2 0 0 1-2 2c-1.105 0-1.64-.444-2-1"/><path d="M15 14a5 5 0 0 0-7.584 2"/><path d="M9.964 6.825C8.019 7.977 9.5 13 8 15"/></svg>`;
                    tag.title = `Abrir dossiê de @${currentProfile} no Hevy Agent`;
                    tag.onclick = (e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        window.open(`http://localhost:3005/lists?tab=shapelist&user=${encodeURIComponent(currentProfile)}`, '_blank');
                    };
                    h2orH4.insertAdjacentElement("beforeend", tag);
                }
            }
        }
    }
}

// ─── 4. BOTÕES NO PERFIL ─────────────────────────────────────────────────────

function injectButtonsInTarget() {
    const urlMatch = window.location.pathname.match(/\/user\/([^\/]+)/);
    if (!urlMatch) return;
    const profileUsername = urlMatch[1].toLowerCase();

    // Container específico do topo do perfil (onde ficam nome, bio e stats)
    const profileHeader = document.querySelector('[class*="sc-d6c26e3e-0"]') || 
                          document.querySelector('[class*="ProfileHeader"]');
                   
    if (!profileHeader) return;

    // Se já existem botões NESTE container, não injeta de novo
    if (profileHeader.querySelector(".hevy-agent-bio-actions")) return;

    const getAvatarImg = () => {
        let exactImg = profileHeader.querySelector('.erYmjZ img') ||
                       profileHeader.querySelector('[class*="sc-d6c26e3e-3"] img') ||
                       profileHeader.querySelector('img[src*="profile"]') ||
                       profileHeader.querySelector('img[class*="Avatar"]');

        if (exactImg && exactImg.src && exactImg.src.includes('http')) return exactImg;
        return null;
    };

    const avatarImg = getAvatarImg();
    if (avatarImg && avatarImg.src) {
        chrome.runtime.sendMessage({
            action: "saveAvatar",
            username: profileUsername,
            avatar: avatarImg.src
        });
    }

    const actionContainer = document.createElement("div");
    actionContainer.className = "hevy-agent-bio-actions";

    const LUCIDE = {
        shield: `<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>`,
        ban: `<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="m4.9 4.9 14.2 14.2"/></svg>`,
        target: `<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></svg>`,
        bicepsFlexed: `<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12.409 13.017A5 5 0 0 1 22 15c0 3.866-4 7-9 7-4.077 0-8.153-.82-10.371-2.462-.426-.316-.631-.832-.62-1.362C2.118 12.723 2.627 2 10 2a3 3 0 0 1 3 3 2 2 0 0 1-2 2c-1.105 0-1.64-.444-2-1"/><path d="M15 14a5 5 0 0 0-7.584 2"/><path d="M9.964 6.825C8.019 7.977 9.5 13 8 15"/></svg>`,
        camera: `<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z"/><circle cx="12" cy="13" r="3"/></svg>`,
        check: `<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>`,
        userPlus: `<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><line x1="19" y1="8" x2="19" y2="14"/><line x1="22" y1="11" x2="16" y2="11"/></svg>`,
        hourglass: `<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 22h14"/><path d="M5 2h14"/><path d="M13.26 11.55a4 4 0 0 0 0-5.1"/><path d="M13.26 12.45a4 4 0 0 1 0 5.1"/><path d="M17 19.5V17c0-2.5-2.5-4-2.5-4"/><path d="M17 4.5V7c0 2.5-2.5 4-2.5-4"/><path d="M7 19.5V17c0-2.5 2.5-4 2.5-4"/><path d="M7 4.5V7c0 2.5 2.5 4 2.5-4"/></svg>`,
        moreHorizontal: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="1.5"/><circle cx="19" cy="12" r="1.5"/><circle cx="5" cy="12" r="1.5"/></svg>`
    };

    const setBtnState = (btn, icon, text) => { btn.innerHTML = `${icon} <span>${text}</span>`; };

    const getNativeFollowBtn = () => {
        const buttons = Array.from(document.querySelectorAll('button'));
        return buttons.find(b => {
            if (b.closest('.hevy-agent-bio-actions')) return false;
            const txt = (b.textContent || '').trim().toLowerCase();
            return txt === 'follow' || txt === 'unfollow' || txt === 'requested' || txt === 'following' || txt === 'pending';
        });
    };

    const proxyFollowBtn = document.createElement("button");
    proxyFollowBtn.className = "hevy-agent-btn";
    proxyFollowBtn.style.display = "none"; // hidden initially until synced

    const syncProxyButton = () => {
        const nativeBtn = getNativeFollowBtn();
        if (nativeBtn) {
            nativeBtn.style.display = 'none'; // hide the original
            proxyFollowBtn.style.display = 'flex';
            const txt = nativeBtn.textContent.trim().toLowerCase();
            
            if (txt === 'unfollow' || txt === 'following') {
                setBtnState(proxyFollowBtn, LUCIDE.check, 'Seguindo');
                proxyFollowBtn.style.backgroundColor = '#12A624';
                proxyFollowBtn.style.color = 'white';
            } else if (txt === 'follow') {
                setBtnState(proxyFollowBtn, LUCIDE.userPlus, 'Seguir');
                proxyFollowBtn.style.backgroundColor = '#3b82f6';
                proxyFollowBtn.style.color = 'white';
            } else if (txt === 'requested' || txt === 'pending') {
                setBtnState(proxyFollowBtn, LUCIDE.hourglass, 'Pendente');
                proxyFollowBtn.style.backgroundColor = '#f59e0b';
                proxyFollowBtn.style.color = 'white';
            }
        } else {
            proxyFollowBtn.style.display = 'none';
        }
    };

    proxyFollowBtn.onclick = (e) => {
        e.preventDefault();
        e.stopPropagation();
        const nativeBtn = getNativeFollowBtn();
        if (nativeBtn) {
            nativeBtn.click();
            setTimeout(syncProxyButton, 50);
            setTimeout(syncProxyButton, 500);
            setTimeout(syncProxyButton, 1000);
        }
    };

    // Keep syncing in case React updates the native button DOM
    setInterval(syncProxyButton, 500);
    syncProxyButton();

    // 1. Injeta primeiro o botão Seguir
    actionContainer.appendChild(proxyFollowBtn);

    // 2. Cria o Menu Dropdown [...] de 3 pontos
    const moreWrapper = document.createElement("div");
    moreWrapper.className = "hevy-agent-more-wrapper";

    const btnMore = document.createElement("button");
    btnMore.className = "hevy-agent-btn-more";
    btnMore.innerHTML = LUCIDE.moreHorizontal;
    btnMore.title = "Opções do Hevy Agent";

    const dropdownMenu = document.createElement("div");
    dropdownMenu.className = "hevy-agent-dropdown-menu";

    const isWhite  = lists.whitelist.includes(profileUsername);
    const isBlack  = lists.blacklist.includes(profileUsername);
    const isHunter = lists.hunterlist.includes(profileUsername);
    const isShape  = lists.shapelist && lists.shapelist.includes(profileUsername);

    if (isWhite || isBlack || isHunter || isShape) {
        btnMore.classList.add("has-active");
    }

    const itemWhite  = createDropdownItem(LUCIDE.shield, "Whitelist", isWhite ? "active-white" : "", () => toggleList("whitelist", profileUsername));
    const itemBlack  = createDropdownItem(LUCIDE.ban, "Blacklist", isBlack ? "active-black" : "", () => toggleList("blacklist", profileUsername));
    const itemHunter = createDropdownItem(LUCIDE.target, "Hunterlist", isHunter ? "active-hunter" : "", () => toggleList("hunterlist", profileUsername));
    const itemShape  = createDropdownItem(LUCIDE.bicepsFlexed, "Shape", isShape ? "active-shape" : "", () => toggleList("shapelist", profileUsername));
    
    const itemPhoto  = createDropdownItem(LUCIDE.camera, "Foto de Perfil", "", () => {
        const img = getAvatarImg();
        if (!img || !img.src) {
            itemPhoto.querySelector('span').textContent = "Sem foto";
            setTimeout(() => { itemPhoto.querySelector('span').textContent = "Foto de Perfil"; }, 2000);
            return;
        }
        itemPhoto.querySelector('span').textContent = "Salvando...";
        chrome.runtime.sendMessage({
            action: "saveAvatar",
            username: profileUsername,
            avatar: img.src
        }, (res) => {
            if (chrome.runtime.lastError || !(res && res.success)) {
                itemPhoto.querySelector('span').textContent = "Erro servidor";
            } else {
                itemPhoto.querySelector('span').textContent = "Foto salva!";
            }
            setTimeout(() => { itemPhoto.querySelector('span').textContent = "Foto de Perfil"; }, 2500);
        });
    });

    dropdownMenu.appendChild(itemWhite);
    dropdownMenu.appendChild(itemBlack);
    dropdownMenu.appendChild(itemHunter);
    dropdownMenu.appendChild(itemShape);
    dropdownMenu.appendChild(itemPhoto);

    moreWrapper.appendChild(btnMore);
    moreWrapper.appendChild(dropdownMenu);

    btnMore.onclick = (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropdownMenu.classList.toggle("show");
    };

    document.addEventListener("click", (e) => {
        if (!moreWrapper.contains(e.target)) {
            dropdownMenu.classList.remove("show");
        }
    });

    actionContainer.appendChild(moreWrapper);
    
    // Prioridade de injeção: Link de Website -> Bio -> Stats Container -> Fim do Header
    const websiteLink = Array.from(profileHeader.querySelectorAll('a')).find(a => {
        const href = a.getAttribute('href') || '';
        return href.startsWith('http') && 
               !href.toLowerCase().includes('/user/' + profileUsername + '/followers') &&
               !href.toLowerCase().includes('/user/' + profileUsername + '/following') &&
               !href.toLowerCase().endsWith('/user/' + profileUsername);
    });

    const paragraphs = Array.from(profileHeader.querySelectorAll('p'));
    const nonStatParagraphs = paragraphs.filter(p => {
        const text = p.innerText.trim().toLowerCase();
        
        // Se contiver apenas números ou indicadores de volume/contagem (ex: 46, 1.2k, 862)
        if (/^[\d\.,kK\+]+$/.test(text)) return false;
        
        // Se contiver termos típicos de estatísticas
        const statKeywords = ["workouts", "followers", "following", "seguidores", "seguindo", "treinos"];
        if (statKeywords.includes(text)) return false;
        
        // Se estiver contido em algum link que leve a seguidores ou seguindo
        if (p.closest('a[href*="/followers"]') || p.closest('a[href*="/following"]')) return false;
        
        // Se estiver dentro de um botão (como o botão Unfollow)
        if (p.closest('button')) return false;
        
        return true;
    });

    const bioArea = nonStatParagraphs.find(p => p.innerText.includes('\n') || p.innerText.length > 40);

    const divs = Array.from(profileHeader.querySelectorAll('div'));
    const statsContainer = divs.reverse().find(div => {
        const text = div.innerText.toLowerCase();
        return text.includes('workouts') && text.includes('followers') && text.includes('following') && 
               div.children.length >= 3;
    });

    if (websiteLink && websiteLink.parentElement) {
        // Se o link está dentro de um parágrafo ou div, injeta após o pai dele para manter o layout
        const linkContainer = websiteLink.closest('p') || websiteLink.closest('div') || websiteLink;
        linkContainer.insertAdjacentElement('afterend', actionContainer);
    } else if (bioArea) {
        bioArea.insertAdjacentElement('afterend', actionContainer);
    } else if (statsContainer) {
        statsContainer.insertAdjacentElement('afterend', actionContainer);
    } else {
        profileHeader.appendChild(actionContainer);
    }
}

function createBioBtn(iconSvg, text, onClick) {
    const btn = document.createElement("button");
    btn.innerHTML = `${iconSvg} <span>${text}</span>`;
    btn.className = "hevy-agent-btn";
    btn.onclick = (e) => { e.preventDefault(); e.stopPropagation(); onClick(); };
    return btn;
}

async function toggleList(type, username) {
    if (type === "shapelist") {
        if (!lists.shapelist) lists.shapelist = [];
        if (lists.shapelist.includes(username)) {
            lists.shapelist = lists.shapelist.filter((u) => u !== username);
        } else {
            lists.shapelist.push(username);
        }
    } else if (type === "hunterlist") {
        if (lists.hunterlist.includes(username)) {
            lists.hunterlist = lists.hunterlist.filter((u) => u !== username);
        } else {
            lists.hunterlist.push(username);
        }
    } else {
        const otherType = type === "whitelist" ? "blacklist" : "whitelist";
        if (lists[type].includes(username)) {
            lists[type] = lists[type].filter((u) => u !== username);
        } else {
            lists[type].push(username);
            lists[otherType] = lists[otherType].filter((u) => u !== username);
            delete lists.frozen_list[username];
            if (type === "whitelist" && !lists.hunterlist.includes(username)) {
                lists.hunterlist.push(username);
            }
        }
    }

    chrome.storage.local.set({ 
        whitelist: lists.whitelist, 
        blacklist: lists.blacklist, 
        frozen_list: lists.frozen_list, 
        hunterlist: lists.hunterlist,
        shapelist: lists.shapelist 
    });
    await postToServer(lists);
    const actions = document.querySelector(".hevy-agent-bio-actions");
    if (actions) actions.remove();
    init();
}

function createDropdownItem(iconSvg, text, activeClass, onClick) {
    const item = document.createElement("button");
    item.className = `hevy-agent-dropdown-item ${activeClass}`.trim();
    item.innerHTML = `${iconSvg} <span>${text}</span>`;
    item.onclick = (e) => {
        e.preventDefault();
        e.stopPropagation();
        onClick();
    };
    return item;
}

// ─── 5. PAINEL DE CONTROLE ───────────────────────────────────────────────────

function createControlPanel() {
    if (document.getElementById("hevy-agent-toggle-panel")) return;

    const toggle = document.createElement("div");
    toggle.id = "hevy-agent-toggle-panel";
    toggle.innerHTML = "📋";
    toggle.onclick = () => {
        const p = document.getElementById("hevy-agent-main-panel");
        p.style.display = p.style.display === "flex" ? "none" : "flex";
        renderPanelLists();
    };
    document.body.appendChild(toggle);

    const panel = document.createElement("div");
    panel.id = "hevy-agent-main-panel";
    panel.innerHTML = `
        <div class="panel-header">
            <span>Hevy Agent</span>
            <div style="display:flex; gap:10px; align-items:center;">
                <span id="hevy-server-status" title="Status do servidor local"></span>
                <span style="cursor:pointer" onclick="this.closest('#hevy-agent-main-panel').style.display='none'">✕</span>
            </div>
        </div>
        <div class="panel-content" style="grid-template-columns: repeat(6, 1fr);">
            <div class="panel-column" id="panel-white"><span class="column-title">⬜ White</span><div class="list-container"></div></div>
            <div class="panel-column" id="panel-black" style="border-left:1px solid #eee;"><span class="column-title">⬛ Black</span><div class="list-container"></div></div>
            <div class="panel-column" id="panel-frozen" style="border-left:1px solid #eee;"><span class="column-title">🧊 Frozen</span><div class="list-container"></div></div>
            <div class="panel-column" id="panel-hunter" style="border-left:1px solid #eee;"><span class="column-title">🎯 Hunter</span><div class="list-container"></div></div>
            <div class="panel-column" id="panel-shape" style="border-left:1px solid #eee;"><span class="column-title">💪 Shape</span><div class="list-container"></div></div>
            <div class="panel-column" id="panel-exercises" style="border-left:1px solid #eee;"><span class="column-title">⭐ Exercícios</span><div class="list-container"></div></div>
        </div>
    `;
    document.body.appendChild(panel);
}

function updateServerStatus(online) {
    const el = document.getElementById("hevy-server-status");
    if (!el) return;
    el.textContent = online ? "🟢 Servidor OK" : "🔴 Servidor offline";
    el.style.fontSize = "9px";
    el.style.color = online ? "#4caf50" : "#f44336";
}

function renderPanelLists() {
    const render = (items, elementId, typeKey) => {
        const container = document.querySelector(`#${elementId} .list-container`);
        if (!container) return;
        const list = typeKey === "frozen" ? Object.keys(items) : (items || []);
        container.innerHTML =
            list.map(
                (user) => `
                <div class="user-row">
                    <a href="/user/${user}">${user}</a>
                    <span class="remove-btn" data-user="${user}" data-type="${typeKey}">✕</span>
                </div>`
            ).join("") || '<p style="font-size:9px; color:#ccc; text-align:center">---</p>';
    };

    render(lists.whitelist,    "panel-white",  "whitelist");
    render(lists.blacklist,    "panel-black",  "blacklist");
    render(lists.frozen_list,  "panel-frozen", "frozen");
    render(lists.hunterlist,   "panel-hunter", "hunterlist");
    render(lists.shapelist,    "panel-shape",  "shapelist");

    const exContainer = document.querySelector("#panel-exercises .list-container");
    if (exContainer) {
        const saved = lists.saved_exercises || [];
        exContainer.innerHTML =
            saved.map((ex) => {
                const exId = typeof ex === "string" ? ex : ex.id;
                const exTitle = typeof ex === "string" ? ex : (ex.title || ex.id);
                return `
                <div class="user-row">
                    <a href="/exercise/${exId}" title="${exTitle}">${exTitle}</a>
                    <span class="remove-btn" data-user="${exId}" data-type="saved_exercises">✕</span>
                </div>`;
            }).join("") || '<p style="font-size:9px; color:#ccc; text-align:center">---</p>';
    }

    document.querySelectorAll(".remove-btn").forEach((btn) => {
        btn.onclick = async (e) => {
            const user = e.target.dataset.user;
            const type = e.target.dataset.type;
            if (type === "frozen") {
                delete lists.frozen_list[user];
            } else if (type === "hunterlist") {
                lists.hunterlist = (lists.hunterlist || []).filter((u) => u !== user);
            } else if (type === "whitelist") {
                lists.whitelist = (lists.whitelist || []).filter((u) => u !== user);
            } else if (type === "blacklist") {
                lists.blacklist = (lists.blacklist || []).filter((u) => u !== user);
            } else if (type === "shapelist") {
                lists.shapelist = (lists.shapelist || []).filter((u) => u !== user);
            } else if (type === "saved_exercises") {
                lists.saved_exercises = (lists.saved_exercises || []).filter((ex) => {
                    const exId = typeof ex === "string" ? ex : ex.id;
                    return exId !== user;
                });
            }
            chrome.storage.local.set({ 
                whitelist: lists.whitelist, 
                blacklist: lists.blacklist, 
                frozen_list: lists.frozen_list, 
                hunterlist: lists.hunterlist,
                shapelist: lists.shapelist,
                saved_exercises: lists.saved_exercises
            });
            await postToServer(lists);
            renderPanelLists();
            applyVisuals();
            syncExerciseSaveButtonState();
        };
    });
}

// ─── 6. OBSERVERS E LOOP ─────────────────────────────────────────────────────

let mutationDebounce = null;
let lastObservedUrl = location.href;

function initMutationObserver() {
    const observer = new MutationObserver(() => {
        const currentUrl = location.href;
        if (currentUrl !== lastObservedUrl) {
            lastObservedUrl = currentUrl;
            const actions = document.querySelector(".hevy-agent-bio-actions");
            if (actions) actions.remove();
            const exActions = document.querySelector(".hevy-agent-exercise-actions");
            if (exActions) exActions.remove();
            init();
            return;
        }

        if (mutationDebounce) clearTimeout(mutationDebounce);
        mutationDebounce = setTimeout(() => {
            injectCustomUI();
        }, 120);
    });
    observer.observe(document.body, { childList: true, subtree: true });
}

function injectCustomUI() {
    injectButtonsInTarget();
    injectExerciseSaveButton();
    applyVisuals();
    processProfileLinks();
    checkProfileEffects();
    injectFeedTabs();
}

// ─── BOTÃO SALVAR EXERCÍCIO (/exercise/<id>) ──────────────────────────────────

function isExerciseSaved(exerciseId) {
    const target = String(exerciseId || "").toLowerCase();
    return (lists.saved_exercises || []).some((ex) => {
        const id = typeof ex === "string" ? ex : ex?.id;
        return String(id || "").toLowerCase() === target;
    });
}

function getExerciseBookmarkIcon(filled) {
    return filled
        ? `<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z"/></svg>`
        : `<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z"/></svg>`;
}

function syncExerciseSaveButtonState() {
    const btn = document.querySelector(".hevy-agent-exercise-save-btn");
    if (!btn) return;
    const exerciseId = btn.dataset.exerciseId;
    const saved = isExerciseSaved(exerciseId);
    const label = saved ? "Exercício salvo (clique para remover)" : "Salvar exercício";
    btn.classList.toggle("active-exercise", saved);
    btn.title = label;
    btn.setAttribute("aria-label", label);
    btn.innerHTML = getExerciseBookmarkIcon(saved);
}

async function toggleSavedExercise(exerciseId, title) {
    const target = String(exerciseId || "").toLowerCase();
    const exists = isExerciseSaved(exerciseId);

    if (exists) {
        lists.saved_exercises = (lists.saved_exercises || []).filter((ex) => {
            const id = typeof ex === "string" ? ex : ex?.id;
            return String(id || "").toLowerCase() !== target;
        });
    } else {
        const cleanTitle = (title || exerciseId).trim();
        lists.saved_exercises = [
            ...(lists.saved_exercises || []),
            {
                id: exerciseId,
                title: cleanTitle,
                url: `https://hevy.com/exercise/${exerciseId}`,
                added_at: new Date().toISOString().slice(0, 10)
            }
        ];
    }

    chrome.storage.local.set({ saved_exercises: lists.saved_exercises });
    syncExerciseSaveButtonState();
    renderPanelLists();
    await postToServer({ saved_exercises: lists.saved_exercises });
}

function findExerciseTitleElement() {
    const h2s = Array.from(document.querySelectorAll("#__next h2, h2"));
    const ignored = new Set(["exercise", "library", "statistics", "history", "how to"]);

    for (const h2 of h2s) {
        const txt = (h2.textContent || "").trim();
        if (!txt || ignored.has(txt.toLowerCase())) continue;
        const parentStyle = h2.parentElement ? window.getComputedStyle(h2.parentElement) : null;
        if (parentStyle && parentStyle.display.includes("flex") && parentStyle.flexDirection === "row") {
            return h2;
        }
    }

    for (const h2 of h2s) {
        const txt = (h2.textContent || "").trim();
        if (txt && !ignored.has(txt.toLowerCase())) return h2;
    }

    const h1 = document.querySelector("h1");
    if (h1 && h1.textContent.trim()) return h1;

    return null;
}

function injectExerciseSaveButton() {
    const exMatch = window.location.pathname.match(/\/exercise\/([^\/\?#]+)/);
    if (!exMatch) {
        document.querySelector(".hevy-agent-exercise-actions")?.remove();
        return;
    }

    const exerciseId = exMatch[1];
    const titleEl = findExerciseTitleElement();
    const rawTitle = (
        (titleEl ? Array.from(titleEl.childNodes).filter(n => n.nodeType === Node.TEXT_NODE).map(n => n.textContent).join("") : "") ||
        titleEl?.textContent ||
        document.title.replace(/\s*[|\-–]\s*Hevy.*$/i, "") ||
        exerciseId
    ).trim();

    const existing = document.querySelector(".hevy-agent-exercise-actions");
    if (existing) {
        const isFloatingFallback = existing.classList.contains("hevy-agent-exercise-actions--floating");
        if (existing.dataset.exerciseId === exerciseId && !(isFloatingFallback && titleEl)) {
            const btn = existing.querySelector(".hevy-agent-exercise-save-btn");
            if (btn && rawTitle && rawTitle !== exerciseId) {
                btn.dataset.exerciseTitle = rawTitle;
            }
            syncExerciseSaveButtonState();
            return;
        }
        existing.remove();
    }

    const container = document.createElement("span");
    container.className = "hevy-agent-exercise-actions";
    container.dataset.exerciseId = exerciseId;

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "hevy-agent-btn hevy-agent-exercise-save-btn hevy-agent-exercise-save-btn--icon";
    btn.dataset.exerciseId = exerciseId;
    btn.dataset.exerciseTitle = rawTitle;
    btn.onclick = (e) => {
        e.preventDefault();
        e.stopPropagation();
        toggleSavedExercise(exerciseId, btn.dataset.exerciseTitle);
    };

    container.appendChild(btn);

    if (titleEl) {
        titleEl.style.display = "inline-flex";
        titleEl.style.alignItems = "center";
        titleEl.style.gap = "10px";
        titleEl.appendChild(container);
    } else {
        const mainEl = document.querySelector("main") || document.querySelector('[role="main"]');
        if (mainEl) {
            mainEl.prepend(container);
        } else {
            container.classList.add("hevy-agent-exercise-actions--floating");
            document.body.appendChild(container);
        }
    }

    syncExerciseSaveButtonState();
}

// ─── 8. FEED TABS (SEGUINDO / DISCOVER) ───────────────────────────────────────

function injectFeedTabs() {
    const isHomeFeed = window.location.pathname === '/' || window.location.pathname === '/home' || window.location.pathname === '/feed';
    if (!isHomeFeed) {
        document.getElementById("hevy-agent-feed-tabs")?.remove();
        return;
    }

    const mainContent = document.querySelector('main') || document.querySelector('[role="main"]');
    if (!mainContent || document.getElementById("hevy-agent-feed-tabs")) return;

    const tabsWrapper = document.createElement("div");
    tabsWrapper.id = "hevy-agent-feed-tabs";
    tabsWrapper.className = "hevy-agent-feed-tabs";
    tabsWrapper.innerHTML = `
        <button class="hevy-agent-feed-tab active" data-tab="following">
            <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
            <span>Seguindo</span>
        </button>
        <button class="hevy-agent-feed-tab" data-tab="discover" title="Abrir Feed Discover no Hevy Agent Dashboard">
            <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/></svg>
            <span>Discover</span>
        </button>
    `;

    tabsWrapper.querySelectorAll('.hevy-agent-feed-tab').forEach(tab => {
        tab.onclick = (e) => {
            e.preventDefault();
            const target = tab.dataset.tab;
            if (target === 'discover') {
                window.open('http://localhost:3000/feed?tab=discover', '_blank');
            }
        };
    });

    const firstChild = mainContent.firstElementChild;
    if (firstChild) {
        mainContent.insertBefore(tabsWrapper, firstChild);
    } else {
        mainContent.appendChild(tabsWrapper);
    }
}

setInterval(() => {
    fetchFromServer();
    init();
}, REFRESH_MS);

// ─── 7. EFEITOS DE PERFIL (FROZEN / BLACKLIST) ───────────────────────────────

function checkProfileEffects() {
    const urlMatch = window.location.pathname.match(/\/user\/([^\/]+)/);
    if (!urlMatch) { 
        removeSnow(); 
        document.body.classList.remove('hevy-agent-blacklisted-profile');
        return; 
    }

    const profileUsername = urlMatch[1].toLowerCase();
    const isFrozen = profileUsername in lists.frozen_list;
    const isBlacklisted = lists.blacklist.includes(profileUsername);

    // Efeito Neve (Frozen)
    if (isFrozen) {
        startSnow(profileUsername, lists.frozen_list[profileUsername]);
    } else {
        removeSnow();
    }

    // Efeito Preto e Branco (Blacklist)
    if (isBlacklisted) {
        document.body.classList.add('hevy-agent-blacklisted-profile');
    } else {
        document.body.classList.remove('hevy-agent-blacklisted-profile');
    }
}

let snowAnimId = null;

function removeSnow() {
    if (snowAnimId) {
        cancelAnimationFrame(snowAnimId);
        snowAnimId = null;
    }
    document.getElementById("hevy-snow-canvas")?.remove();
    document.getElementById("hevy-frozen-banner")?.remove();
}

function startSnow(username, frozenSince) {
    if (document.getElementById("hevy-snow-canvas")) return;

    let diasCongelado = 0;
    if (frozenSince) {
        try {
            const msDiff = new Date() - new Date(frozenSince);
            diasCongelado = Math.floor(msDiff / (1000 * 60 * 60 * 24));
            if (diasCongelado < 0) diasCongelado = 0;
        } catch (e) {
            console.error("Erro ao calcular dias de congelamento:", e);
        }
    }

    const injectBanner = () => {
        if (document.getElementById("hevy-frozen-banner")) return;
        const anchor = document.querySelector(".gKWaVS") || document.querySelector('[class*="sc-f08fd1e7"]') || document.querySelector("main") || document.body;
        const banner = document.createElement("div");
        banner.id = "hevy-frozen-banner";
        
        const svgIcon = `<svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink: 0; margin-right: 4px; display: inline-block; vertical-align: middle;"><line x1="2" x2="22" y1="12" y2="12"/><line x1="12" x2="12" y1="2" y2="22"/><path d="m20 16-4-4 4-4"/><path d="m4 8 4 4-4 4"/><path d="m16 20-4-4-4 4"/><path d="m8 4 4 4 4-4"/><path d="m7.5 7.5 9 9"/><path d="m16.5 7.5-9 9"/></svg>`;
        
        banner.innerHTML = `<span style="display: inline-flex; align-items: center; justify-content: center; gap: 6px;">${svgIcon} <strong>${'@'}${username}</strong> está congelado há ${diasCongelado} ${diasCongelado === 1 ? 'dia' : 'dias'} — nenhuma ação será tomada por 90 dias</span><button id="hevy-frozen-close" title="Fechar">✕</button>`;
        anchor.parentNode?.insertBefore(banner, anchor) || anchor.prepend(banner);
        document.getElementById("hevy-frozen-close").onclick = () => { removeSnow(); };
    };

    injectBanner();
    
    const canvas = document.createElement("canvas");
    canvas.id = "hevy-snow-canvas";
    canvas.width  = window.innerWidth;
    canvas.height = window.innerHeight;
    document.body.appendChild(canvas);

    const ctx = canvas.getContext("2d");
    const FLAKE_COUNT = 80;
    const flakes = Array.from({ length: FLAKE_COUNT }, () => ({
        x: Math.random() * canvas.width,
        y: Math.random() * canvas.height - canvas.height,
        r: Math.random() * 3 + 1,
        speed: Math.random() * 1.2 + 0.4,
        drift: Math.random() * 0.6 - 0.3,
        alpha: Math.random() * 0.5 + 0.4,
        wobble: Math.random() * Math.PI * 2,
    }));

    function draw() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        flakes.forEach((f) => {
            f.wobble += 0.02;
            f.x += f.drift + Math.sin(f.wobble) * 0.4;
            f.y += f.speed;
            if (f.y > canvas.height) { f.y = -f.r * 2; f.x = Math.random() * canvas.width; }
            if (f.x > canvas.width)  f.x = 0;
            if (f.x < 0)             f.x = canvas.width;
            ctx.beginPath();
            ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(200, 235, 255, ${f.alpha})`;
            ctx.fill();
        });
        snowAnimId = requestAnimationFrame(draw);
    }
    
    // Inicia o loop
    snowAnimId = requestAnimationFrame(draw);
    
    window.addEventListener("resize", () => {
        const c = document.getElementById("hevy-snow-canvas");
        if (c) {
            c.width  = window.innerWidth;
            c.height = window.innerHeight;
        }
    });
}

(function () {
  // Server-backed auth. Session lives in an httpOnly cookie; we cache the
  // current user object in memory once /api/me resolves so the topbar
  // can render synchronously after the first paint.

  let currentUser = null;
  let hostEl = null;

  // Subscribers notified whenever the auth state changes (login / logout /
  // initial session resolution). Lets pages re-render their auth-gated content
  // in place instead of requiring a full reload.
  const changeListeners = new Set();
  function emitChange() {
    const snapshot = currentUser;
    changeListeners.forEach(fn => {
      try { fn(snapshot); } catch (err) { /* a faulty listener must not break others */ }
    });
    try {
      document.dispatchEvent(new CustomEvent("umc:authchange", { detail: { user: snapshot } }));
    } catch (err) { /* CustomEvent unsupported — DOM-event path is best-effort */ }
  }

  const CSS = `
    .auth-controls {
      display: inline-flex; align-items: center; gap: 8px;
      margin-left: 4px;
    }
    .auth-btn-login, .auth-btn-logout {
      display: inline-flex; align-items: center; gap: 6px;
      padding: 7px 14px;
      border-radius: 999px;
      font-size: 0.84rem;
      font-weight: 700;
      letter-spacing: 0.01em;
      cursor: pointer;
      text-decoration: none;
      transition: 0.18s ease;
      font-family: inherit;
    }
    .auth-btn-login {
      background: transparent;
      border: 1.5px solid rgba(255,255,255,0.4);
      color: var(--ris-text-strong, #f1f5fb);
    }
    .auth-btn-login:hover {
      background: rgba(255,255,255,0.08);
      border-color: var(--ris-text-strong, #f1f5fb);
    }
    .auth-btn-logout {
      background: transparent;
      border: 1.5px solid rgba(255,255,255,0.25);
      color: var(--ris-muted, #b6becc);
      padding: 6px 12px;
      font-size: 0.85rem;
    }
    .auth-btn-logout:hover {
      border-color: rgba(255,255,255,0.5);
      color: var(--ris-text-strong, #f1f5fb);
    }
    .auth-user-chip {
      display: inline-flex; align-items: center; gap: 8px;
      padding: 4px 12px 4px 4px;
      background: rgba(255,255,255,0.06);
      border: 1px solid rgba(255,255,255,0.12);
      border-radius: 999px;
      color: var(--ris-text-strong, #f1f5fb);
      font-size: 0.88rem;
      font-weight: 600;
      cursor: pointer;
      transition: 0.15s ease;
      font-family: inherit;
    }
    .auth-user-chip:hover { background: rgba(255,255,255,0.10); border-color: rgba(255,255,255,0.22); }
    .auth-user-chip .auth-caret {
      margin-left: 2px; opacity: 0.65; transition: transform 0.18s ease;
    }
    .auth-user-chip[aria-expanded="true"] .auth-caret { transform: rotate(180deg); }
    .auth-user-chip .auth-avatar {
      width: 26px; height: 26px;
      border-radius: 50%;
      background: linear-gradient(135deg, #6ed9f5, #ff8a3d);
      color: #0d1120;
      display: inline-flex; align-items: center; justify-content: center;
      font-size: 0.82rem; font-weight: 700;
    }

    .auth-user-wrap { position: relative; display: inline-flex; }
    .auth-menu {
      position: absolute;
      top: calc(100% + 8px);
      right: 0;
      min-width: 180px;
      background: linear-gradient(180deg, #1a2034, #141929);
      border: 1px solid rgba(255,255,255,0.14);
      border-radius: 12px;
      box-shadow: 0 18px 36px -12px rgba(0,0,0,0.6);
      padding: 6px;
      z-index: 1100;
      display: none;
    }
    .auth-menu.is-open { display: block; }
    .auth-menu-header {
      padding: 8px 12px 10px;
      border-bottom: 1px solid rgba(255,255,255,0.08);
      margin-bottom: 6px;
    }
    .auth-menu-header .name {
      color: var(--ris-text-strong, #f1f5fb);
      font-size: 0.92rem; font-weight: 700;
    }
    .auth-menu-header .meta {
      color: var(--ris-muted, #b6becc);
      font-size: 0.76rem;
      margin-top: 2px;
    }
    .auth-menu-item {
      display: flex; align-items: center; gap: 10px;
      width: 100%;
      padding: 9px 12px;
      background: transparent; border: 0;
      color: var(--ris-text, #d4dae6);
      font-size: 0.9rem;
      font-family: inherit;
      text-align: left;
      border-radius: 8px;
      cursor: pointer;
      text-decoration: none;
      transition: background 0.12s ease;
    }
    .auth-menu-item:hover { background: rgba(255,255,255,0.08); color: var(--ris-text-strong, #f1f5fb); }
    .auth-menu-item svg { opacity: 0.7; }
    .auth-menu-sep {
      height: 1px;
      margin: 6px 4px;
      background: rgba(255,255,255,0.08);
    }

    .auth-modal[hidden] { display: none; }
    .auth-modal {
      position: fixed; inset: 0; z-index: 1200;
      display: flex; align-items: center; justify-content: center;
      padding: 24px;
    }
    .auth-modal-backdrop {
      position: absolute; inset: 0;
      background: rgba(6, 9, 18, 0.78);
      backdrop-filter: blur(6px);
    }
    .auth-modal-dialog {
      position: relative;
      width: min(440px, 100%);
      max-height: calc(100vh - 60px);
      overflow-y: auto;
      background: linear-gradient(180deg, #1a2034, #141929);
      border: 1px solid rgba(255,255,255,0.12);
      border-radius: 16px;
      box-shadow: 0 30px 60px -20px rgba(0,0,0,0.7);
      color: var(--ris-text, #d4dae6);
      padding: 26px 28px 22px;
    }
    .auth-modal-close {
      position: absolute; top: 12px; right: 12px;
      width: 32px; height: 32px;
      display: inline-flex; align-items: center; justify-content: center;
      background: rgba(0,0,0,0.35); border: 0;
      color: var(--ris-text-strong, #f1f5fb);
      border-radius: 8px; cursor: pointer; transition: 0.18s ease;
    }
    .auth-modal-close:hover { background: rgba(0,0,0,0.55); }
    .auth-tabs {
      display: flex;
      width: 100%;
      background: rgba(255,255,255,0.05);
      border-radius: 10px;
      padding: 4px;
      margin-bottom: 18px;
    }
    .auth-tab {
      flex: 1 1 0;
      text-align: center;
      padding: 9px 18px;
      border-radius: 7px;
      background: transparent; border: 0;
      color: var(--ris-muted, #b6becc);
      font-size: 0.9rem; font-weight: 600;
      cursor: pointer;
      transition: 0.15s ease;
      font-family: inherit;
    }
    .auth-tab.is-active {
      background: rgba(255,255,255,0.12);
      color: var(--ris-text-strong, #f1f5fb);
    }
    .auth-form { display: none; }
    .auth-form.is-active { display: block; }
    .auth-field {
      display: block;
      margin-bottom: 12px;
    }
    .auth-field-label {
      display: block;
      font-size: 0.78rem;
      color: var(--ris-muted, #b6becc);
      margin-bottom: 6px;
      letter-spacing: 0.02em;
    }
    .auth-field-label .opt { color: rgba(255,255,255,0.35); font-weight: 400; }
    .auth-field-input {
      width: 100%;
      box-sizing: border-box;
      padding: 10px 12px;
      background: rgba(0,0,0,0.25);
      border: 1px solid rgba(255,255,255,0.12);
      border-radius: 8px;
      color: var(--ris-text-strong, #f1f5fb);
      font-size: 0.95rem;
      font-family: inherit;
      transition: border-color 0.15s ease;
    }
    .auth-field-input:focus {
      outline: none;
      border-color: rgba(255,255,255,0.4);
    }
    .auth-submit {
      width: 100%;
      margin-top: 6px;
      padding: 11px 16px;
      background: var(--ris-text-strong, #f1f5fb);
      color: #0d1120;
      border: 0; border-radius: 8px;
      font-size: 0.96rem; font-weight: 700;
      cursor: pointer;
      transition: filter 0.15s ease;
      font-family: inherit;
    }
    .auth-submit:hover:not(:disabled) { filter: brightness(0.92); }
    .auth-submit:disabled { opacity: 0.5; cursor: not-allowed; }
    .auth-feedback {
      min-height: 1.2em;
      font-size: 0.85rem;
      margin-top: 10px;
    }
    .auth-feedback.is-err { color: #f08a8a; }
    .auth-feedback.is-ok { color: #7fd49b; }
    .auth-hint {
      margin: 0 0 14px;
      font-size: 0.86rem;
      color: var(--ris-muted, #b6becc);
      line-height: 1.5;
    }
    .auth-form h3 {
      margin: 0 0 12px;
      font-size: 1.18rem;
      color: var(--ris-text-strong, #f1f5fb);
    }

  `;

  function injectStyle() {
    const s = document.createElement("style");
    s.textContent = CSS;
    document.head.appendChild(s);
  }

  // -- API client ---------------------------------------------------------------

  async function api(path, opts = {}) {
    const init = {
      method: opts.method || "GET",
      credentials: "same-origin",
      headers: { "Accept": "application/json" },
    };
    if (opts.body !== undefined) {
      init.headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(opts.body);
    }
    let res;
    try {
      res = await fetch(path, init);
    } catch (e) {
      return { ok: false, status: 0, data: { error: "network_error" } };
    }
    let data = {};
    try { data = await res.json(); } catch (_) {}
    return { ok: res.ok, status: res.status, data };
  }

  async function fetchMe() {
    const r = await api("/api/me");
    currentUser = (r.ok && r.data && r.data.user) || null;
    return currentUser;
  }

  // -- error message map -------------------------------------------------------

  const ERR_MSGS = {
    username_required: ["请输入用户名", "Username is required."],
    email_invalid:     ["请输入有效的邮箱", "Please enter a valid email."],
    password_required: ["请输入 Token", "Token is required."],
    team_required:     ["请填写队伍名", "Team name is required."],
    username_taken:    ["用户名已被注册", "Username is already taken."],
    email_taken:       ["邮箱已被注册", "Email is already registered."],
    duplicate:         ["用户名或邮箱已被注册", "Username or email is already registered."],
    invalid_credentials: ["邮箱或 Token 错误", "Invalid email or token."],
    missing_fields:    ["请输入邮箱和 Token", "Please fill in both fields."],
    email_required:    ["请使用邮箱登录（不支持用户名）", "Please log in with your email (username is not accepted)."],
    too_many_attempts: ["登录失败次数过多，请稍后再试", "Too many failed attempts. Please try again later."],
    signup_disabled:   ["注册需通过邮件申请开通，暂不支持自助注册", "Sign-up is by email application only; self-service registration is disabled."],
    bad_json:          ["请求格式错误", "Malformed request."],
    network_error:     ["网络错误，请稍后重试", "Network error, please try again."],
  };
  function msgFor(code) {
    const m = ERR_MSGS[code];
    return m || [code || "未知错误", code || "Unknown error."];
  }

  // -- modal + topbar UI -------------------------------------------------------

  function buildModal() {
    const root = document.createElement("div");
    root.className = "auth-modal";
    root.id = "authModal";
    root.setAttribute("role", "dialog");
    root.setAttribute("aria-modal", "true");
    root.hidden = true;
    root.innerHTML = `
      <div class="auth-modal-backdrop" data-auth-close></div>
      <div class="auth-modal-dialog">
        <button type="button" class="auth-modal-close" data-auth-close aria-label="Close">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6L6 18M6 6l12 12"/></svg>
        </button>
        <div class="auth-tabs no-i18n">
          <button type="button" class="auth-tab is-active" data-tab="login"><span class="lang-zh">登录</span><span class="lang-en">Login</span></button>
          <button type="button" class="auth-tab" data-tab="register"><span class="lang-zh">注册</span><span class="lang-en">Register</span></button>
        </div>

        <form class="auth-form is-active no-i18n" data-form="login" novalidate>
          <h3><span class="lang-zh">欢迎回来</span><span class="lang-en">Welcome back</span></h3>
          <p class="auth-hint"><span class="lang-zh">使用邮箱和 Token 登录</span><span class="lang-en">Sign in with your email and token.</span></p>
          <label class="auth-field">
            <span class="auth-field-label"><span class="lang-zh">邮箱</span><span class="lang-en">Email</span></span>
            <input class="auth-field-input" name="identifier" type="email" autocomplete="email" required>
          </label>
          <label class="auth-field">
            <span class="auth-field-label"><span class="lang-zh">Token</span><span class="lang-en">Token</span></span>
            <input class="auth-field-input" name="password" type="password" autocomplete="current-password" required>
          </label>
          <button type="submit" class="auth-submit"><span class="lang-zh">登录</span><span class="lang-en">Log In</span></button>
          <div class="auth-feedback" data-feedback></div>
        </form>

        <div class="auth-form no-i18n" data-form="register">
          <h3><span class="lang-zh">注册</span><span class="lang-en">Register</span></h3>
          <p class="auth-hint">
            <span class="lang-zh">本平台账号需通过邮件申请开通：请发送邮件至 <a href="mailto:challenge_support@unitree.com">challenge_support@unitree.com</a> 申请注册。具体格式与要求请参考<a href="https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh" target="_blank" rel="noopener noreferrer">参赛手册</a>。</span>
            <span class="lang-en">Accounts are provisioned by email. Send a request to <a href="mailto:challenge_support@unitree.com">challenge_support@unitree.com</a> to apply. For the required format and details, see the <a href="https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh" target="_blank" rel="noopener noreferrer">competition handbook</a>.</span>
          </p>
          <div class="auth-feedback" data-feedback></div>
        </div>
      </div>
    `;
    document.body.appendChild(root);
    return root;
  }

  function renderControls(host) {
    const session = currentUser;
    if (session) {
      const initial = (session.username || "?").charAt(0).toUpperCase();
      host.innerHTML = `
        <div class="auth-user-wrap no-i18n">
          <button type="button"
                  class="auth-user-chip"
                  data-auth-menu-toggle
                  aria-haspopup="true"
                  aria-expanded="false"
                  title="${escAttr(session.email || "")}">
            <span class="auth-avatar">${escHtml(initial)}</span>
            <span>${escHtml(session.username)}</span>
            <svg class="auth-caret" width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>
          </button>
          <div class="auth-menu" data-auth-menu role="menu">
            <div class="auth-menu-header">
              <div class="name">${escHtml(session.username)}</div>
              <div class="meta">${escHtml(session.email || "")}</div>
            </div>
            <a class="auth-menu-item" href="profile.html" role="menuitem">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
              <span><span class="lang-zh">我的主页</span><span class="lang-en">My Profile</span></span>
            </a>
            <div class="auth-menu-sep"></div>
            <button type="button" class="auth-menu-item" data-auth-logout role="menuitem">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>
              <span><span class="lang-zh">退出</span><span class="lang-en">Logout</span></span>
            </button>
          </div>
        </div>
      `;
    } else {
      host.innerHTML = `
        <button type="button" class="auth-btn-login" data-auth-open="login"><span class="lang-zh">登录/注册</span><span class="lang-en">Login/Register</span></button>
      `;
    }
  }

  function escHtml(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }
  function escAttr(s) {
    return escHtml(s).replace(/"/g, "&quot;");
  }

  function closeUserMenu() {
    if (!hostEl) return;
    const toggle = hostEl.querySelector("[data-auth-menu-toggle]");
    const menu = hostEl.querySelector("[data-auth-menu]");
    if (toggle) toggle.setAttribute("aria-expanded", "false");
    if (menu) menu.classList.remove("is-open");
  }
  function toggleUserMenu(toggleEl) {
    if (!hostEl) return;
    const menu = hostEl.querySelector("[data-auth-menu]");
    if (!menu) return;
    const open = menu.classList.toggle("is-open");
    toggleEl.setAttribute("aria-expanded", open ? "true" : "false");
  }

  function attachControls() {
    const topbar = document.querySelector(".topbar-controls");
    if (!topbar) return null;
    let host = topbar.querySelector(".auth-controls");
    if (!host) {
      host = document.createElement("div");
      host.className = "auth-controls no-i18n";
      // Place auth controls AFTER the language switch so language sits to the
      // LEFT of the user name.
      const langSwitch = topbar.querySelector(".lang-switch");
      if (langSwitch && langSwitch.nextSibling) topbar.insertBefore(host, langSwitch.nextSibling);
      else topbar.appendChild(host);
    }
    renderControls(host);
    return host;
  }

  function setupModal(modal) {
    function close() {
      modal.hidden = true;
      document.body.style.overflow = "";
    }
    function open(tab) {
      modal.hidden = false;
      document.body.style.overflow = "hidden";
      switchTab(tab || "login");
      modal.querySelectorAll("[data-feedback]").forEach(el => { el.textContent = ""; el.className = "auth-feedback"; });
    }
    function switchTab(name) {
      modal.querySelectorAll(".auth-tab").forEach(b => {
        b.classList.toggle("is-active", b.getAttribute("data-tab") === name);
      });
      modal.querySelectorAll(".auth-form").forEach(f => {
        f.classList.toggle("is-active", f.getAttribute("data-form") === name);
      });
    }

    modal.querySelectorAll("[data-auth-close]").forEach(el => el.addEventListener("click", close));
    modal.querySelectorAll(".auth-tab").forEach(b => {
      b.addEventListener("click", () => switchTab(b.getAttribute("data-tab")));
    });
    document.addEventListener("keydown", e => {
      if (e.key === "Escape" && !modal.hidden) close();
    });

    document.addEventListener("click", e => {
      const opener = e.target.closest("[data-auth-open]");
      if (opener) {
        e.preventDefault();
        open(opener.getAttribute("data-auth-open"));
        return;
      }
      const menuToggle = e.target.closest("[data-auth-menu-toggle]");
      if (menuToggle) {
        e.preventDefault();
        toggleUserMenu(menuToggle);
        return;
      }
      const logout = e.target.closest("[data-auth-logout]");
      if (logout) {
        closeUserMenu();
        api("/api/logout", { method: "POST" }).then(() => {
          currentUser = null;
          if (hostEl) renderControls(hostEl);
          emitChange();
        });
        return;
      }
      // Click outside any open user menu → close it.
      if (!e.target.closest(".auth-user-wrap")) closeUserMenu();
    });

    document.addEventListener("keydown", e => {
      if (e.key === "Escape") closeUserMenu();
    });

    const loginForm = modal.querySelector("[data-form='login']");

    loginForm.addEventListener("submit", async e => {
      e.preventDefault();
      const fb = loginForm.querySelector("[data-feedback]");
      const btn = loginForm.querySelector(".auth-submit");
      const fd = new FormData(loginForm);
      const id = String(fd.get("identifier") || "").trim();
      const pw = String(fd.get("password") || "");
      if (!id || !pw) { feedback(fb, "err", ...msgFor("missing_fields")); return; }
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(id)) { feedback(fb, "err", ...msgFor("email_required")); return; }

      btn.disabled = true;
      try {
        const r = await api("/api/login", { method: "POST", body: { identifier: id, password: pw } });
        if (!r.ok) {
          feedback(fb, "err", ...msgFor((r.data && r.data.error) || "invalid_credentials"));
          return;
        }
        currentUser = r.data.user;
        feedback(fb, "ok", "已登录，欢迎回来，" + currentUser.username + "", "Signed in. Welcome back, " + currentUser.username + ".");
        emitChange();
        setTimeout(() => { close(); if (hostEl) renderControls(hostEl); loginForm.reset(); }, 500);
      } finally {
        btn.disabled = false;
      }
    });
  }

  function feedback(el, kind, zhMsg, enMsg) {
    el.className = "auth-feedback is-" + kind;
    el.innerHTML = `<span class="lang-zh">${escHtml(zhMsg)}</span><span class="lang-en">${escHtml(enMsg)}</span>`;
  }

  async function init() {
    injectStyle();
    hostEl = attachControls();
    if (!hostEl) return;
    const modal = buildModal();
    setupModal(modal);
    // Resolve current session, then re-render the topbar.
    await fetchMe();
    renderControls(hostEl);
    emitChange();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  // Public surface for other scripts that want to know who's logged in.
  window.UMCAuth = {
    getUser: () => currentUser,
    refresh: fetchMe,
    // Subscribe to auth-state changes; returns an unsubscribe fn. The callback
    // receives the current user object (or null when logged out).
    onChange: (fn) => {
      if (typeof fn === "function") changeListeners.add(fn);
      return () => changeListeners.delete(fn);
    },
  };
})();

/* Petri Party accounts: stats from this browser for everyone, plus optional Google sign-in (Supabase, shared with
   Anime Party) that syncs Daily results, Endless bests and Progress across devices, with friends and a friend leaderboard.
   Loaded after the game script; talks to it through window events (pp:daily, pp:endless, pp:stats, pp:progress, pp:summary). */
(function () {
  "use strict";
  const CFG = window.PP_ACCOUNTS && window.AP_SUPABASE ? window.AP_SUPABASE : null;
  const EXN = { m: "MCAT", d: "DAT", o: "OAT", a: "PA-CAT" }, EXS = ["m", "d", "o", "a"];
  const gid = e => "petri_" + e, MAXP = 800;
  const $ = (s, el = document) => el.querySelector(s);
  const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const LS = {
    get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} },
    del(k) { try { localStorage.removeItem(k); } catch (e) {} }
  };
  const PG = () => window.PP_GAME || {};
  const curEx = () => (PG().exam && PG().exam()) || "m";
  const tday = () => today();
  const addDays = (d, n) => { const t = new Date(d + "T12:00:00Z"); t.setUTCDate(t.getUTCDate() + n); return t.toISOString().slice(0, 10); };
  const cfu = p => (p * 10).toLocaleString();

  /* ---------------- this browser's finished Dailies: pp-d-YYYY-MM-DD-<exam> ---------------- */
  function localDays() {
    const out = [];
    for (let i = 0; i < localStorage.length; i++) {
      const k = localStorage.key(i), m = /^pp-d-(\d{4}-\d\d-\d\d)-([mdoa])$/.exec(k || "");
      if (!m) continue;
      const v = LS.get(k, null); if (!v || !Array.isArray(v.res) || v.res.length !== 7) continue;
      out.push({ game: gid(m[2]), day: m[1], score: Math.min(MAXP, v.res.reduce((t, r) => t + (r.p || 0), 0)), save: v });
    }
    return out;
  }
  function statsFor(rows, g) {
    const r = rows.filter(x => x.game === g).sort((a, b) => a.day < b.day ? -1 : 1);
    const days = new Set(r.map(x => x.day));
    let cur = 0, d = days.has(tday()) ? tday() : addDays(tday(), -1);
    while (days.has(d)) { cur++; d = addDays(d, -1); }
    let bestRun = 0, run = 0, prev = null;
    for (const x of r) { run = prev && addDays(prev, 1) === x.day ? run + 1 : 1; bestRun = Math.max(bestRun, run); prev = x.day; }
    const sc = r.map(x => x.score);
    return { rows: r, played: r.length, streak: cur, bestStreak: bestRun, best: sc.length ? Math.max(...sc) : 0,
             avg: sc.length ? Math.round(sc.reduce((a, b) => a + b, 0) / sc.length) : 0 };
  }

  /* ---------------- Supabase (loaded only when accounts are on) ---------------- */
  let sb = null, user = null, profile = null, remoteRows = null, remoteEndless = {}, ready = false;
  const url0 = new URL(location.href), authCode = url0.searchParams.get("code");
  function loadLib() {
    return new Promise((res, rej) => {
      if (window.supabase) return res();
      const s = document.createElement("script"); s.src = "/vendor/supabase.js"; s.onload = res; s.onerror = rej; document.head.appendChild(s);
    });
  }
  function cleanUrl() {
    const u = new URL(location.href); ["code", "error", "error_code", "error_description", "state"].forEach(k => u.searchParams.delete(k));
    history.replaceState(null, "", u.pathname + (u.searchParams.toString() ? "?" + u.searchParams : "") + u.hash);
  }
  async function init() {
    if (!CFG) { ready = true; return; }
    const btn = $("#acctBtn"); if (btn) btn.hidden = false;
    try { await loadLib(); } catch (e) { ready = true; return; }
    sb = window.supabase.createClient(CFG.url, CFG.key, { auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: false, flowType: "pkce", storageKey: "pp-auth" } });
    sb.auth.onAuthStateChange((ev, session) => {
      const was = user && user.id; user = session ? session.user : null;
      if (user && user.id !== was) setTimeout(onSignedIn, 0);
      if (!user) { asks = { incoming: [], outgoing: [] }; asksKey = ""; profile = null; remoteRows = null; remoteEndless = {}; }
      paintButton(); repaint();
    });
    if (authCode) {
      const { error } = await sb.auth.exchangeCodeForSession(authCode);
      cleanUrl(); if (error) toast("Sign-in didn't finish: " + errText(error));
    } else if (url0.searchParams.get("error")) { toast("Sign-in was cancelled."); cleanUrl(); }
    ready = true; repaint();
  }
  async function onSignedIn() {
    await loadProfile(); await sync();
    const pend = LS.get("pp-pendingAdd", null);
    if (pend && profile && profile.username) { LS.del("pp-pendingAdd"); await addFriend(pend, true); }
    paintButton(); repaint(); fillFriendsToday(); loadAsks();
  }
  async function loadProfile() {
    const { data } = await sb.from("profiles").select("id, username, friend_code, display_name, avatar_kind, avatar_value, avatar_bg").eq("id", user.id).maybeSingle();
    profile = data || null;
  }

  // Progress (per-question accuracy, Review Misses, best Endless streak): merge both sides so nothing is lost
  function localSave() { return { stats: LS.get("pp-stats", { q: {}, days: [] }), miss: LS.get("pp-miss", []), ubest: LS.get("pp-ubest", 0) || 0 }; }
  function merge(a, b) {
    const q = Object.assign({}, a.stats.q);
    for (const [id, r] of Object.entries((b.stats && b.stats.q) || {})) { const o = q[id] || [0, 0]; q[id] = [Math.max(o[0], r[0] || 0), Math.max(o[1], r[1] || 0)]; }
    const days = [...new Set([...(a.stats.days || []), ...((b.stats && b.stats.days) || [])])].sort().slice(-400);
    return { stats: { q, days }, miss: [...new Set([...(a.miss || []), ...(b.miss || [])])], ubest: Math.max(a.ubest || 0, b.ubest || 0) };
  }
  function applyLocal(s) {
    LS.set("pp-stats", s.stats); LS.set("pp-miss", s.miss); LS.set("pp-ubest", s.ubest);
    if (PG().setST) PG().setST(s.stats);  // the game's in-memory copy
  }
  async function syncSave() {
    const { data } = await sb.from("app_saves").select("data").eq("user_id", user.id).eq("app", "petri").maybeSingle();
    const m = data && data.data ? merge(localSave(), data.data) : localSave();
    applyLocal(m);
    await sb.from("app_saves").upsert([{ user_id: user.id, app: "petri", data: m, updated_at: new Date().toISOString() }], { onConflict: "user_id,app" });
  }
  let saveT = null;
  window.addEventListener("pp:stats", () => { if (!sb || !user) return; clearTimeout(saveT); saveT = setTimeout(() => syncSave().catch(() => {}), 8000); });
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden" && saveT) { clearTimeout(saveT); saveT = null; syncSave().catch(() => {}); } });

  async function sync() {
    if (!user) return;
    const mine = localDays().map(x => ({ user_id: user.id, game: x.game, day: x.day, score: x.score, save: x.save }));
    for (let i = 0; i < mine.length; i += 100)
      await sb.from("daily_scores").upsert(mine.slice(i, i + 100), { onConflict: "user_id,game,day", ignoreDuplicates: true });
    const { data: rows } = await sb.from("daily_scores").select("game, day, score").eq("user_id", user.id).like("game", "petri_%").order("day", { ascending: false }).limit(5000);
    remoteRows = rows || [];
    const { data: ebs } = await sb.from("endless_best").select("game, best").eq("user_id", user.id).like("game", "petri_%");
    remoteEndless = {}; (ebs || []).forEach(x => remoteEndless[x.game] = x.best);
    await syncSave().catch(() => {});
    // today's Daily finished on another device? show that result here
    for (const e of EXS) {
      const key = `pp-d-${tday()}-${e}`, local = LS.get(key, null);
      if (local && local.res && local.res.length === 7) continue;
      if (!remoteRows.some(r => r.game === gid(e) && r.day === tday())) continue;
      const { data } = await sb.from("daily_scores").select("save").eq("user_id", user.id).eq("game", gid(e)).eq("day", tday()).maybeSingle();
      if (data && data.save && Array.isArray(data.save.res)) {
        LS.set(key, data.save);
        const v = PG().view && PG().view(); if (e === curEx() && (v === "daily" || v === "home")) PG().go(v);
      }
    }
  }
  window.addEventListener("pp:daily", async ev => {
    const d = ev.detail; if (!sb || !user) return;
    const g = gid(d.exam), score = Math.min(MAXP, d.score);
    await sb.from("daily_scores").upsert([{ user_id: user.id, game: g, day: d.day, score, save: d.save }], { onConflict: "user_id,game,day", ignoreDuplicates: true });
    if (remoteRows && !remoteRows.some(r => r.game === g && r.day === d.day)) remoteRows.unshift({ game: g, day: d.day, score });
    leaderCache = {}; fillFriendsToday();
  });
  window.addEventListener("pp:endless", ev => {
    const d = ev.detail, g = gid(d.exam);
    const loc = LS.get("pp-ebest", {}); loc[g] = Math.max(loc[g] || 0, d.best); LS.set("pp-ebest", loc);
    if (!sb || !user) return;
    sb.from("endless_best").upsert([{ user_id: user.id, game: g, best: d.best }], { onConflict: "user_id,game" }).then(() => {});
    remoteEndless[g] = Math.max(remoteEndless[g] || 0, d.best);
  });

  /* ---------------- friends ---------------- */
  const errText = e => (e && (e.message || e.error_description)) || "Something went wrong";
  async function addFriend(who, quiet) {
    if (!sb || !user) { LS.set("pp-pendingAdd", who); return openAcct(); }
    const { data, error } = await sb.rpc("dolled_friend_request", { who });
    toast(error ? errText(error) : data.status === "friends" ? `You and ${data.name} are now friends 🎉` : data.status === "already" ? `You're already friends with ${data.name}` : `Request sent to ${data.name}. You're friends once they accept 💌`);
    if (!error) { const i = $("[data-aform=add] input"); if (i) i.value = ""; leaderCache = {}; await refreshFriends(); fillFriendsToday(); }
    return !error;
  }
  // adding someone sends a request they accept or decline (the same requests on all the Party sites)
  let asks = { incoming: [], outgoing: [] }, asksKey = "";
  async function loadAsks() {
    if (!sb || !user) return;
    const { data, error } = await sb.rpc("dolled_friend_requests");
    if (!error && data) asks = data;
    asksKey = JSON.stringify(asks); paintButton();
  }
  // redraw only the friends block, keeping a half-typed name
  async function refreshFriends() {
    if (!user || !profile || !profile.username || !$("#afriends")) return;
    const typed = ($("[data-aform=add] input") || {}).value;
    const h = await friendsHTML(), box = $("#afriends");
    if (!box) return;
    box.innerHTML = h;
    const i = $("[data-aform=add] input"); if (i && typed) i.value = typed;
  }
  setInterval(async () => {
    if (!sb || !user || document.visibilityState !== "visible" || (document.activeElement && document.activeElement.matches("[data-aform=add] input"))) return;
    const was = asksKey; await loadAsks();
    if (asksKey !== was) { leaderCache = {}; refreshFriends(); }
  }, 45000);
  function asksHTML() {
    const row = (p, buttons) => `<li>${av(p)}<span>${esc(p.display_name || p.username || "A player")}${p.display_name && p.username ? ` <small>@${esc(p.username)}</small>` : ""}</span>${buttons}</li>`;
    const inc = asks.incoming || [], out = asks.outgoing || [];
    return (inc.length ? `<h4>Friend requests (${inc.length})</h4><ul class="afr">${inc.map(p => row(p, `<button class="sm go" data-reqyes="${+p.id}">Accept</button><button class="sm" data-reqno="${+p.id}">Decline</button>`)).join("")}</ul>` : "")
      + (out.length ? `<h4>Waiting for an answer</h4><ul class="afr">${out.map(p => row(p, `<button class="linkbtn" data-reqcancel="${+p.id}">Cancel request</button>`)).join("")}</ul>` : "");
  }
  let leaderCache = {};
  async function leaderboard(g) {
    if (leaderCache[g]) return leaderCache[g];
    const { data, error } = await sb.rpc("leaderboard", { g, d: tday() });
    return error ? [] : (leaderCache[g] = data || []);
  }
  async function friendList() {
    const { data: fr } = await sb.from("friendships").select("friend_id").eq("user_id", user.id);
    const ids = (fr || []).map(x => x.friend_id); if (!ids.length) return [];
    const { data } = await sb.from("profiles").select("username, friend_code, display_name, avatar_kind, avatar_value, avatar_bg").in("id", ids);
    return (data || []).sort((a, b) => (a.username || "").localeCompare(b.username || ""));
  }
  const inviteLink = () => `${location.origin}${location.pathname}?add=${profile.friend_code}`;
  const av = p => window.AP_AVATARS ? `<span class="pav">${window.AP_AVATARS.html(p)}</span>` : "";

  /* ---------------- UI ---------------- */
  function paintButton() {
    const b = $("#acctBtn"); if (!b) return;
    b.innerHTML = user ? (profile ? `${av(profile)}<span>${esc(profile.username ? "@" + profile.username : "Account")}</span>` : "Account") : "Sign in";
    b.classList.toggle("in", !!user);
    const waiting = user ? (asks.incoming || []).length : 0;
    b.classList.toggle("new", waiting > 0);
    b.setAttribute("aria-label", waiting ? "Your account: you have a friend request" : "Your account");
  }
  function rowsFor() {
    const map = {};
    localDays().forEach(x => map[x.game + x.day] = x);
    (remoteRows || []).forEach(x => { if (!map[x.game + x.day]) map[x.game + x.day] = x; });
    return Object.values(map);
  }
  function scoreChart(rows) {
    const days = []; for (let i = 29; i >= 0; i--) days.push(addDays(tday(), -i));
    const by = {}; rows.forEach(r => by[r.day] = r.score);
    const W = 300, H = 80, bw = W / 30;
    const bars = days.map((d, i) => {
      const v = by[d];
      if (v == null) return `<rect x="${i * bw + 1.5}" y="${H - 3}" width="${bw - 3}" height="3" rx="1.5" class="hz"><title>${d}: not played</title></rect>`;
      const h = Math.max(4, Math.round(v / MAXP * (H - 6)));
      return `<rect x="${i * bw + 1.5}" y="${H - h}" width="${bw - 3}" height="${h}" rx="2" class="hb"><title>${d}: ${cfu(v)} CFU</title></rect>`;
    }).join("");
    return `<svg class="hist" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="Daily scores for the last 30 days">${bars}</svg><div class="histlab"><span>30 days ago</span><span>today</span></div>`;
  }
  function streakCal(rows) {  // 26 weeks, Sunday-first columns
    const by = {}; rows.forEach(r => by[r.day] = r.score);
    const t = tday(), dow = new Date(t + "T12:00:00Z").getUTCDay(), start = addDays(t, -(25 * 7 + dow));
    const C = 12, G = 3; let cells = "";
    for (let w = 0; w < 26; w++) for (let d = 0; d < 7; d++) {
      const day = addDays(start, w * 7 + d); if (day > t) continue;
      const v = by[day], lvl = v == null ? 0 : v >= 500 ? 4 : v >= 350 ? 3 : v >= 200 ? 2 : 1;
      cells += `<rect x="${w * (C + G)}" y="${d * (C + G)}" width="${C}" height="${C}" rx="3" class="cl${lvl}"><title>${day}: ${v == null ? "not played" : cfu(v) + " CFU"}</title></rect>`;
    }
    const W = 26 * (C + G) - G, H = 7 * (C + G) - G;
    return `<div class="calwrap"><svg class="cal" viewBox="0 0 ${W} ${H}" role="img" aria-label="Days you played the Daily in the last 26 weeks">${cells}</svg></div>
      <div class="callab"><span>Less</span><i class="cl0"></i><i class="cl1"></i><i class="cl2"></i><i class="cl3"></i><i class="cl4"></i><span>More CFU</span></div>`;
  }
  function examPicker(sel) { return `<div class="apick">${EXS.map(e => `<button class="${e === sel ? "on" : ""}" data-ax="${e}">${EXN[e]}</button>`).join("")}</div>`; }
  let asel = null;
  function statsHTML() {
    const e = asel || curEx(), g = gid(e), s = statsFor(rowsFor(), g);
    const eb = Math.max((LS.get("pp-ebest", {})[g]) || 0, remoteEndless[g] || 0);
    const tiles = [["🔥", s.streak, "Current streak"], ["🏆", s.bestStreak, "Best streak"], ["⭐", s.best ? cfu(s.best) : 0, "Highest score (CFU)"],
                   ["📅", s.played, "Dailies played"], ["📊", s.avg ? cfu(s.avg) : 0, "Average (CFU)"], ["♾️", eb, "Endless best streak"]];
    const recent = s.rows.slice(-8).reverse();
    return `${examPicker(e)}<div class="atiles">${tiles.map(t => `<div><span>${t[0]}</span><b>${t[1]}</b><small>${t[2]}</small></div>`).join("")}</div>
      <div class="agrid"><div><h4>Score history · last 30 days</h4>${scoreChart(s.rows)}</div><div><h4>Streak history · last 26 weeks</h4>${streakCal(s.rows)}</div></div>
      ${recent.length ? `<h4>Recent ${EXN[e]} Dailies</h4><ul class="arecent">${recent.map(r => `<li><span>${r.day}</span><b>${cfu(r.score)} CFU</b></li>`).join("")}</ul>` : `<p class="muted">No ${EXN[e]} Daily Cultures finished yet.</p>`}`;
  }
  const GICON = `<svg viewBox="0 0 48 48" width="20" height="20" aria-hidden="true"><path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z"/><path fill="#FF3D00" d="m6.3 14.7 6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z"/><path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.2 0-9.6-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z"/><path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C37 39.2 44 34 44 24c0-1.3-.1-2.4-.4-3.5z"/></svg>`;
  function signInHTML() {
    return `<div class="asignin"><div><b>Save your progress on every device</b><p class="muted">Sign in with Google to keep your streaks, scores and Review Misses in sync, and add friends to a leaderboard. Your scores from this browser come with you.</p></div>
      <div class="gsi"></div></div>`;
  }
  function usernameHTML() {
    const guess = (user.email || "").split("@")[0].toLowerCase().replace(/[^a-z0-9_]/g, "").slice(0, 20);
    return `<form class="aform" data-aform="uname"><h4>Pick a username</h4><p class="muted">Friends find you by it. 3 to 20 characters: letters, numbers and _.</p>
      <div class="addrow"><input name="u" maxlength="20" autocomplete="off" value="${esc(guess)}" aria-label="Username"><button class="go">Save</button></div><p class="aerr" id="unErr"></p></form>`;
  }
  function lbTable(lb, compact) {
    if (!lb || !lb.length) return `<p class="muted">Nobody to compare with yet.</p>`;
    const sorted = lb.slice().sort((a, b) => (b.score ?? -1) - (a.score ?? -1) || (b.best || 0) - (a.best || 0));
    return `<table class="alb"><thead><tr><th></th><th>Player</th><th>Today</th>${compact ? "" : "<th>Best</th><th>🔥</th><th>♾️</th>"}</tr></thead><tbody>${sorted.map((r, i) =>
      `<tr class="${r.me ? "me" : ""}"><td>${r.score != null ? i + 1 : ""}</td><td><span class="lbp">${av(r)}<span>${esc(r.display_name || r.username)}${r.me ? " (you)" : ""}</span></span></td>
       <td>${r.score != null ? cfu(r.score) : "—"}</td>${compact ? "" : `<td>${r.best != null ? cfu(r.best) : "—"}</td><td>${r.streak || 0}</td><td>${r.endless || 0}</td>`}</tr>`).join("")}</tbody></table>`;
  }
  async function friendsHTML() {
    const e = asel || curEx();
    const [lb, fl] = await Promise.all([leaderboard(gid(e)), friendList(), loadAsks()]);
    const pend = LS.get("pp-pendingAdd", null);
    return `<h3 class="ah">Friends</h3>
      <div class="ame">Your friend code <code>${esc(profile.friend_code)}</code><button class="sm" data-aact="copylink">Copy invite link</button><button class="sm" data-aact="copycode">Copy code</button></div>
      <form class="aform" data-aform="add"><div class="addrow"><input name="who" autocomplete="off" placeholder="Friend code or username" value="${esc(pend || "")}" aria-label="Friend code or username"><button class="go">Send request</button></div><div class="sugg" id="sugg"></div></form>
      <p class="muted small">They choose whether to accept.</p>
      ${asksHTML()}
      <h4>Today's ${EXN[e]} leaderboard</h4>${lbTable(lb)}
      <p class="muted small">Today and Best are Daily Culture scores in CFU. 🔥 is the current Daily streak and ♾️ the best Endless streak.</p>
      <h4>Your friends (${fl.length})</h4>${fl.length ? `<ul class="afr">${fl.map(f => `<li>${av(f)}<span>${esc(f.display_name || f.username || f.friend_code)}${f.username ? ` <small>@${esc(f.username)}</small>` : ""}</span><button class="linkbtn" data-arm="${esc(f.username || f.friend_code)}">Remove</button></li>`).join("")}</ul>` : `<p class="muted">Share your invite link or code to add your first friend.</p>`}`;
  }
  async function signIn(onFail) {
    if (!sb) { toast("Sign-in is still loading, try again in a second."); return onFail && onFail(); }
    const back = location.origin + location.pathname + "#progress";
    const { error } = await sb.auth.signInWithOAuth({ provider: "google", options: { redirectTo: back } });
    if (error) { toast(errText(error)); onFail && onFail(); }
  }
  // Google Identity Services button (popup / FedCM). Google then names this site, petriparty.xyz, instead of the database's address.
  let gsiReady = null, gsiInit = null, rawNonce = null;
  const sha256 = async t => Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t)))).map(b => b.toString(16).padStart(2, "0")).join("");
  function loadGsi() {
    return gsiReady || (gsiReady = new Promise((res, rej) => { const s = document.createElement("script"); s.src = "https://accounts.google.com/gsi/client"; s.async = true; s.onload = res; s.onerror = rej; document.head.appendChild(s); }));
  }
  async function initGsi() {
    if (gsiInit) return gsiInit;
    return (gsiInit = (async () => {
      await loadGsi();
      rawNonce = Array.from(crypto.getRandomValues(new Uint8Array(16))).map(b => b.toString(16).padStart(2, "0")).join("");
      google.accounts.id.initialize({ client_id: window.AP_GOOGLE_CLIENT, nonce: await sha256(rawNonce), use_fedcm_for_button: true, ux_mode: "popup", context: "signin",
        callback: async resp => {
          const { error } = await sb.auth.signInWithIdToken({ provider: "google", token: resp.credential, nonce: rawNonce });
          if (error) { toast("Sign-in failed: " + errText(error)); gsiInit = null; mountGoogle(); }
          else { toast("Signed in ✓"); closeModal(); }
        } });
    })());
  }
  async function mountGoogle() {
    const boxes = document.querySelectorAll(".gsi:not([data-done])"); if (!boxes.length || !sb) return;
    try { if (!window.AP_GOOGLE_CLIENT) throw 0; await initGsi(); }
    catch (e) { boxes.forEach(b => { b.dataset.done = 1; b.innerHTML = `<button class="gbtn" data-aact="google">${GICON}<span>Sign in with Google</span></button>`; }); return; }
    boxes.forEach(b => { b.dataset.done = 1; b.innerHTML = ""; google.accounts.id.renderButton(b, { theme: "outline", size: "large", shape: "pill", text: "signin_with", logo_alignment: "left", width: Math.min(280, Math.max(200, b.clientWidth || 260)) }); });
  }
  function signInModal() {
    let m = $("#ppSignin");
    if (!m) {
      m = document.createElement("div"); m.id = "ppSignin"; m.className = "ppmodal"; m.setAttribute("role", "dialog"); m.setAttribute("aria-modal", "true"); m.setAttribute("aria-label", "Sign in");
      m.innerHTML = `<div class="ppmcard"><button class="ppx" data-close aria-label="Close">✕</button><h3>Sign in to Petri Party</h3>
        <p class="muted">Keep your streaks, scores and Review Misses on every device, and compete with friends.</p><div class="gsi"></div>
        <p class="muted small">One account works on Petri Party and <a href="https://www.animeparty.top/" target="_blank" rel="noopener">Anime Party</a>. <a href="/privacy">Privacy</a></p></div>`;
      m.addEventListener("click", e => { if (e.target === m || e.target.closest("[data-close]")) closeModal(); });
      document.body.appendChild(m);
    }
    const g = m.querySelector(".gsi"); delete g.dataset.done;
    m.classList.add("open"); mountGoogle();
  }
  function closeModal() { const m = $("#ppSignin"); if (m) m.classList.remove("open"); }
  document.addEventListener("keydown", e => { if (e.key === "Escape") closeModal(); });
  let delSure = false;
  async function paint() {
    const el = $("#acct"); if (!el) return;
    const nl = $("#localnote"); if (nl) nl.hidden = !!user;
    if (nl && !CFG) nl.textContent = "Progress is saved in this browser only, so it won't follow you to another device.";
    let head = "";
    if (user && profile) head = `<div class="ahead">${av(profile)}<div><b>${esc(profile.display_name || (profile.username ? "@" + profile.username : "Your account"))}</b>${profile.username ? `<small>@${esc(profile.username)}</small>` : ""}<small class="muted">Signed in as ${esc(user.email || "")} · synced across your devices</small></div><button class="sm" data-aact="signout">Sign out</button></div>`;
    else if (user) head = `<div class="ahead"><div><b>Signing in…</b></div></div>`;
    let html = `<section class="acctbox">${head}${CFG && !user && ready ? signInHTML() : ""}${statsHTML()}`;
    if (!CFG) html += `<p class="muted small">These stats are saved in this browser.</p>`;
    else if (profile && !profile.username) html += usernameHTML();
    html += `<div id="afriends">${user && profile && profile.username ? `<p class="muted">Loading friends…</p>` : ""}</div>`;
    if (user && profile) html += `<p class="muted small apriv">Your account is shared with <a href="https://www.animeparty.top/account/" target="_blank" rel="noopener">Anime Party</a>, where you can change your picture and display name. <a href="/privacy">Privacy</a> · <button class="linkbtn" data-aact="delete">${delSure ? "Tap again to permanently delete your account (both sites)" : "Delete my account"}</button></p>`;
    el.innerHTML = html + `</section>`;
    mountGoogle();
    if (user && profile && profile.username) { const f = await friendsHTML(); const box = $("#afriends"); if (box) box.innerHTML = f; }
  }
  function repaint() { if ($("#acct")) paint(); }
  window.addEventListener("pp:progress", () => { asel = null; delSure = false; paint(); });
  function lastExam() {
    let best = null;
    for (let i = 0; i < localStorage.length; i++) { const m = /^pp-d-(\d{4}-\d\d-\d\d)-([mdoa])$/.exec(localStorage.key(i) || ""); if (m && (!best || m[1] > best[0])) best = [m[1], m[2]]; }
    return best ? best[1] : "m";
  }
  function openAcct() {
    const g = PG();
    if (g.exam && !g.exam()) {
      const k = lastExam();
      if (g.pathmode) { location.href = "/" + g.slug[k] + "#progress"; return; }
      g.setExam(k);
    }
    if (g.go) g.go("progress");
    const waiting = (asks.incoming || []).length;      // go straight to the requests if someone is waiting
    setTimeout(() => { const a = (waiting && $("#afriends")) || $("#acct"); if (a) a.scrollIntoView({ behavior: "smooth", block: "start" }); }, waiting ? 600 : 50); }

  document.addEventListener("click", async e => {
    if (e.target.closest("#acctBtn")) { const b = e.target.closest("#acctBtn"); if (!user && sb) return signInModal(); return openAcct(); }
    const o = e.target.closest("[data-open-acct]"); if (o) { e.preventDefault(); return openAcct(); }
    const t = e.target.closest("#acct button, #friendsToday button"); if (!t) return;
    if (t.dataset.ax) { asel = t.dataset.ax; return paint(); }
    if (t.dataset.reqyes || t.dataset.reqno) {
      t.disabled = true; const yes = !!t.dataset.reqyes;
      const { error } = await sb.rpc("dolled_friend_answer", { request: +(t.dataset.reqyes || t.dataset.reqno), accept: yes });
      toast(error ? errText(error) : yes ? "You're friends now 🎉" : "Request declined"); leaderCache = {}; await loadAsks(); return refreshFriends();
    }
    if (t.dataset.reqcancel) {
      t.disabled = true; const { error } = await sb.rpc("dolled_friend_cancel", { request: +t.dataset.reqcancel });
      toast(error ? errText(error) : "Request cancelled"); return refreshFriends();
    }
    if (t.dataset.arm) { if (!t.dataset.sure) { t.dataset.sure = 1; t.textContent = "Tap again to remove"; return; } await sb.rpc("remove_friend", { who: t.dataset.arm }); leaderCache = {}; return paint(); }
    if (t.dataset.pick) { const f = $("[data-aform=add] input"); f.value = t.dataset.pick; $("#sugg").innerHTML = ""; return; }
    const a = t.dataset.aact;
    if (a === "google") { t.disabled = true; signIn(() => { t.disabled = false; }); }
    if (a === "signout") { await sb.auth.signOut(); paint(); }
    if (a === "copycode") copy(profile.friend_code, "Friend code copied");
    if (a === "copylink") copy(inviteLink(), "Invite link copied");
    if (a === "delete") {
      if (!delSure) { delSure = true; return paint(); }
      const { error } = await sb.rpc("delete_account"); if (error) return toast(errText(error));
      await sb.auth.signOut(); delSure = false; toast("Your account was deleted."); paint();
    }
  });
  let sT;
  document.addEventListener("input", e => {
    if (!e.target.matches("[data-aform=add] input") || !sb) return;
    clearTimeout(sT); const q = e.target.value.trim();
    if (q.length < 2 || /^[A-Z2-9]{8}$/.test(q)) { $("#sugg").innerHTML = ""; return; }
    sT = setTimeout(async () => {
      const { data } = await sb.rpc("search_users", { q });
      const el = $("#sugg"); if (el) el.innerHTML = (data || []).map(r => `<button type="button" data-pick="${esc(r.username)}">@${esc(r.username)}</button>`).join("");
    }, 250);
  });
  document.addEventListener("submit", async e => {
    const f = e.target; if (!f.matches("[data-aform]")) return; e.preventDefault();
    if (f.dataset.aform === "add") { const who = f.who.value.trim(); if (!who) return; LS.del("pp-pendingAdd"); if (await addFriend(who)) f.who.value = ""; }
    if (f.dataset.aform === "uname") {
      const u = f.u.value.trim().toLowerCase(), err = $("#unErr");
      if (!/^[a-z0-9_]{3,20}$/.test(u)) { err.textContent = "Use 3 to 20 letters, numbers or _."; return; }
      const { error } = await sb.rpc("set_username", { u });
      if (error) { err.textContent = errText(error); return; }
      await loadProfile(); paintButton();
      const pend = LS.get("pp-pendingAdd", null); if (pend) { LS.del("pp-pendingAdd"); await addFriend(pend); }
      paint(); fillFriendsToday();
    }
  });
  function copy(text, msg) { try { navigator.clipboard.writeText(text).then(() => toast(msg), () => toast(text)); } catch (e) { toast(text); } }
  function toast(msg) {
    let t = $("#pptoast"); if (!t) { t = document.createElement("div"); t.id = "pptoast"; t.setAttribute("role", "status"); document.body.appendChild(t); }
    t.textContent = msg; t.classList.add("show"); clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove("show"), 2800);
  }

  // friends' scores on the Daily results screen
  async function fillFriendsToday() {
    const el = $("#friendsToday"); if (!el || !CFG) return;
    if (!user) { el.innerHTML = `<div class="ftoday"><p class="muted">Sign in to save this result on every device and compare with friends. <button class="linkbtn" data-open-acct>Sign in</button></p></div>`; return; }
    if (!profile || !profile.username) { el.innerHTML = `<div class="ftoday"><p class="muted"><button class="linkbtn" data-open-acct>Pick a username</button> to add friends.</p></div>`; return; }
    leaderCache = {};
    const lb = await leaderboard(gid(curEx()));
    el.innerHTML = `<div class="ftoday"><h4>Friends today</h4>${lb.length > 1 ? lbTable(lb, true) : `<p class="muted">Add friends to see their scores here. <button class="linkbtn" data-open-acct>Add friends</button></p>`}</div>`;
  }
  window.addEventListener("pp:summary", fillFriendsToday);

  // invite links: ?add=CODE
  const inv = url0.searchParams.get("add");
  if (inv) {
    LS.set("pp-pendingAdd", inv.toUpperCase().replace(/[^A-Z0-9_]/g, ""));
    const u = new URL(location.href); u.searchParams.delete("add"); history.replaceState(null, "", u.pathname + (u.searchParams.toString() ? "?" + u.searchParams : "") + "#progress");
    setTimeout(openAcct, 0);
  }
  window.PP_ACCOUNT = { localDays, statsFor, open: openAcct };
  init();
  if ($("#acct")) paint();
})();

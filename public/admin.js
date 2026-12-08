const $ = id => document.getElementById(id);
let lastKeys = [];

async function api(path, method = "GET", body) {
  const r = await fetch(path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
    credentials: "same-origin",
  });
  const data = await r.json().catch(() => ({}));
  if (r.status === 401 && path !== "/api/admin/login") showLogin();
  return data;
}

function showLogin() { $("login").classList.remove("hidden"); $("panel").hidden = true; }
function showPanel() { $("login").classList.add("hidden"); $("panel").hidden = false; load(); }

const fmt = t => (t ? new Date(Number(t)).toLocaleString("es-DO", { hour12: false }) : "—");

function el(tag, props = {}, text) {
  const e = document.createElement(tag);
  Object.assign(e, props);
  if (text !== undefined) e.textContent = text;
  return e;
}

async function load() {
  const d = await api("/api/admin/keys");
  if (!d.ok) return;
  $("count").textContent = d.keys.length + " KEYS";
  const tb = $("rows");
  tb.replaceChildren();
  d.keys.forEach(k => {
    const state = k.status === "revoked" ? ["REVOCADA", "revoked"] : k.hwid ? ["EN USO", "used"] : ["LIBRE", "free"];
    const tr = el("tr");
    tr.append(
      el("td", { className: "k" }, k.key),
      el("td", {}, k.note || "—"),
      (() => { const td = el("td"); td.append(el("span", { className: "tag " + state[1] }, state[0])); return td; })(),
      el("td", {}, k.hwid ? String(k.hwid).slice(0, 10) : "—"),
      el("td", {}, fmt(k.created)),
      el("td", {}, fmt(k.activatedAt)),
    );
    const td = el("td");
    const btn = (label, action, cls = "") => {
      const b = el("button", { className: "mini " + cls }, label);
      b.onclick = async () => {
        if (action === "delete" && !confirm("¿Borrar esta key?")) return;
        if (action === "reset" && !confirm("¿Liberar la PC ligada? La key podrá activarse en otra PC.")) return;
        await api("/api/admin/manage", "POST", { key: k.key, action });
        load();
      };
      return b;
    };
    const copy = el("button", { className: "mini" }, "Copiar");
    copy.onclick = () => navigator.clipboard.writeText(k.key);
    td.append(copy);
    if (k.hwid) td.append(btn("Liberar PC", "reset"));
    td.append(k.status === "revoked" ? btn("Restaurar", "restore") : btn("Revocar", "revoke"));
    td.append(btn("Borrar", "delete", "del"));
    tr.append(td);
    tb.append(tr);
  });
}

$("gen").onclick = async () => {
  $("gen").disabled = true;
  const d = await api("/api/admin/generate", "POST", { count: $("qty").value, note: $("note").value });
  $("gen").disabled = false;
  if (!d.ok) return alert(d.error || "Error");
  lastKeys = d.keys;
  $("out").hidden = false;
  $("outActions").hidden = false;
  $("out").textContent = d.keys.join("\n");
  load();
};
$("copyAll").onclick = () => navigator.clipboard.writeText(lastKeys.join("\n"));
$("dl").onclick = () => {
  const a = el("a", { href: URL.createObjectURL(new Blob([lastKeys.join("\n")], { type: "text/plain" })), download: "keys.txt" });
  a.click();
};

$("loginForm").addEventListener("submit", async e => {
  e.preventDefault();
  const d = await api("/api/admin/login", "POST", { password: $("pass").value });
  if (d.ok) { $("pass").value = ""; showPanel(); }
  else { $("loginMsg").className = "err"; $("loginMsg").textContent = d.error || "Error"; }
});
$("logout").onclick = async () => { await api("/api/admin/login", "POST", { action: "logout" }); showLogin(); };

(async () => {
  const d = await api("/api/admin/login");
  d.admin ? showPanel() : showLogin();
})();

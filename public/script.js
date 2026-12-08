// El bot corre en la PC del usuario; este panel (alojado en Vercel) le habla
// al "puente" local que abre Panel_Web.bat en http://127.0.0.1:8420
const BRIDGE = "http://127.0.0.1:8420";

const bootLines = [
  "INITIALIZING FAMILY GLOCK CORE...",
  "LOADING PRIVATE MODULES // AUTH: PENDING",
  "CHECKING SYSTEM INTEGRITY // 100%",
  "LOCAL API CONNECTION // READY",
  "FAMILY GLOCK CORE READY."
];

const $ = id => document.getElementById(id);
const boot = $("bootLog");
const consoleBody = $("consoleBody");
const gate = $("gate");
let licensed = false;

function addLog(message, type = "ok") {
  const line = document.createElement("div");
  line.className = `linea ${type}`;
  const time = new Date().toLocaleTimeString("es-DO", { hour12: false });
  line.textContent = `[${time}] ${message}`;
  consoleBody.appendChild(line);
  consoleBody.scrollTop = consoleBody.scrollHeight;
}

let index = 0;
function bootNext() {
  if (index >= bootLines.length) return;
  const p = document.createElement("div");
  boot.appendChild(p);
  let i = 0;
  const timer = setInterval(() => {
    p.textContent = "> " + bootLines[index].slice(0, i++);
    if (i > bootLines[index].length) {
      clearInterval(timer);
      index++;
      setTimeout(bootNext, 120);
    }
  }, 8);
}
bootNext();
addLog("FAMILY GLOCK dashboard loaded.", "info");

async function bridge(path, method = "GET", body) {
  const r = await fetch(BRIDGE + path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  return { status: r.status, data: await r.json() };
}

function showGate(title, text, { form = false } = {}) {
  gate.classList.remove("hidden");
  $("gateTitle").textContent = title;
  $("gateText").textContent = text;
  $("keyForm").hidden = !form;
}

async function refreshLicense() {
  try {
    const { data } = await bridge("/api/license");
    $("gateHwid").textContent = data.hwid ? "ID de equipo: " + data.hwid.slice(0, 12) : "";
    if (data.licensed) {
      if (!licensed) addLog("Licencia válida (" + data.key + ").", "ok");
      licensed = true;
      gate.classList.add("hidden");
      $("licPill").textContent = "LICENSED";
    } else {
      licensed = false;
      $("licPill").textContent = "LOCKED";
      showGate("Ingresá tu key", data.message || "Necesitás una key para usar el panel.", { form: true });
    }
  } catch (e) {
    licensed = false;
    $("licPill").textContent = "OFFLINE";
    showGate("Bot local no detectado", "Abrí Panel_Web.bat en tu PC y dejá esa ventana abierta. Si el navegador pregunta por acceso a la red local, permitilo.");
  }
}
refreshLicense();
setInterval(refreshLicense, 5000);

$("keyForm").addEventListener("submit", async ev => {
  ev.preventDefault();
  const msg = $("gateMsg");
  msg.className = ""; msg.textContent = "Verificando…";
  try {
    const { data } = await bridge("/api/license", "POST", { key: $("keyInput").value });
    msg.className = data.ok ? "ok" : "err";
    msg.textContent = data.message || (data.ok ? "Activada." : "Error.");
    if (data.ok) refreshLicense();
  } catch (e) {
    msg.className = "err"; msg.textContent = "No se pudo contactar con el bot local.";
  }
});

const actions = {
  start: { endpoint: "/api/start", waiting: "Launching main.py in a new CMD..." },
  calibrate: { endpoint: "/api/calibrate", waiting: "Opening calibrate.py in a new CMD..." },
  install: { endpoint: "/api/install", waiting: "Opening dependency installer in a new CMD..." },
  status: { endpoint: "/api/status", waiting: "Checking installed dependencies..." }
};

document.querySelectorAll("[data-action]").forEach(button => {
  button.addEventListener("click", async () => {
    const action = actions[button.dataset.action];
    if (!action) return;
    if (!licensed) return addLog("Activá tu key primero.", "err");

    button.disabled = true;
    addLog(action.waiting, "info");
    try {
      const { data } = await bridge(action.endpoint, "POST");
      if (data.ok === false) {
        addLog(`ERROR: ${data.error || "server error"}`, "err");
      } else if (button.dataset.action === "status") {
        if (data.paquetes && data.paquetes.length) data.paquetes.forEach(x => addLog(`  ${x}`, "ok"));
        else addLog("No relevant packages detected.", "err");
      } else {
        addLog(data.mensaje || "Command launched.", "ok");
      }
    } catch (error) {
      addLog("No se pudo conectar con el bot local. Abrí Panel_Web.bat y dejá su ventana abierta.", "err");
    } finally {
      button.disabled = false;
    }
  });
});

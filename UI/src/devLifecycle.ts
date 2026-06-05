/** Dev-only: stop local servers when the last dashboard tab closes. */

const STORAGE_KEY = "capital-flow-dev-tabs";
const CONTROL = "http://127.0.0.1:8099";

function tabId(): string {
  let id = sessionStorage.getItem("capital-flow-tab-id");
  if (!id) {
    id = crypto.randomUUID();
    sessionStorage.setItem("capital-flow-tab-id", id);
  }
  return id;
}

function readTabs(): Set<string> {
  try {
    return new Set(JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]"));
  } catch {
    return new Set();
  }
}

function writeTabs(tabs: Set<string>) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify([...tabs]));
}

function pingControl() {
  fetch(`${CONTROL}/ping`, { method: "POST" }).catch(() => {});
}

function requestShutdown() {
  if (navigator.sendBeacon) {
    navigator.sendBeacon(`${CONTROL}/shutdown`, "");
  } else {
    fetch(`${CONTROL}/shutdown`, { method: "POST", keepalive: true }).catch(() => {});
  }
}

export function registerDevAutoShutdown(): () => void {
  if (!import.meta.env.DEV) {
    return () => {};
  }

  const id = tabId();
  const tabs = readTabs();
  tabs.add(id);
  writeTabs(tabs);
  pingControl();

  const heartbeat = window.setInterval(pingControl, 10_000);

  const onPageHide = () => {
    const current = readTabs();
    current.delete(id);
    writeTabs(current);
    if (current.size === 0) {
      requestShutdown();
    }
  };

  window.addEventListener("pagehide", onPageHide);

  return () => {
    window.clearInterval(heartbeat);
    window.removeEventListener("pagehide", onPageHide);
  };
}

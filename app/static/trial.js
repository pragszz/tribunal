// Keeps a running trial up to date. Only the parts that changed are replaced,
// so that a speech does not move while someone is reading it.
const WAIT = 1500;
const latest = new Map();
for (const part of document.querySelectorAll("[data-live]")) latest.set(part.id, part.innerHTML);

async function update() {
  try {
    const response = await fetch(location.href, { cache: "no-store" });
    if (!response.ok) {
      location.reload();
      return;
    }
    const page = new DOMParser().parseFromString(await response.text(), "text/html");
    if (page.getElementById("status").dataset.status !== "running") {
      location.reload();
      return;
    }
    for (const fresh of page.querySelectorAll("[data-live]")) {
      if (latest.get(fresh.id) === fresh.innerHTML) continue;
      latest.set(fresh.id, fresh.innerHTML);
      document.getElementById(fresh.id).innerHTML = fresh.innerHTML;
    }
    document.dispatchEvent(new Event("trial-updated"));
  } catch {
    // The server cannot be reached. The next attempt may work.
  }
  setTimeout(update, WAIT);
}

setTimeout(update, WAIT);

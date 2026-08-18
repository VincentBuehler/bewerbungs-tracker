const STATUS_LABELS = {
  entwurf: "Entwurf",
  beworben: "Beworben",
  gespraech: "Gespräch",
  angebot: "Angebot",
  absage: "Absage",
  zurueckgezogen: "Zurückgezogen",
};

const el = (id) => document.getElementById(id);
const board = el("board");
let currentDetailId = null;

async function api(path, options) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const detail = Array.isArray(body.detail)
      ? body.detail.map((d) => d.msg).join(", ")
      : body.detail || `Fehler ${res.status}`;
    throw new Error(detail);
  }
  return res.status === 204 ? null : res.json();
}

function escapeHtml(value) {
  const div = document.createElement("div");
  div.textContent = value ?? "";
  return div.innerHTML;
}

function formatDate(value) {
  return value ? new Date(value).toLocaleDateString("de-CH") : "–";
}

function daysUntil(value) {
  const diff = new Date(value) - new Date();
  return Math.ceil(diff / 86400000);
}

// --- Kanban-Board ---------------------------------------------------------

async function loadBoard() {
  const search = el("search").value.trim();
  const columns = await api("/api/applications/board");
  const filtered = columns.map((column) => ({
    ...column,
    applications: search
      ? column.applications.filter((a) =>
          `${a.company.name} ${a.role}`.toLowerCase().includes(search.toLowerCase())
        )
      : column.applications,
  }));

  board.innerHTML = filtered
    .map(
      (column) => `<div class="column" data-status="${column.status}">
        <div class="column-head">
          <span class="column-title">${STATUS_LABELS[column.status]}</span>
          <span class="column-count">${column.applications.length}</span>
        </div>
        <div class="column-body">
          ${column.applications.map(cardHtml).join("") ||
            '<p class="empty">Keine Einträge</p>'}
        </div>
      </div>`
    )
    .join("");

  attachDragHandlers();
  loadCompanyList();
}

function cardHtml(app) {
  let deadline = "";
  if (app.deadline) {
    const days = daysUntil(app.deadline);
    const urgent = days <= 3 ? " urgent" : "";
    deadline = `<span class="deadline${urgent}">${
      days < 0 ? "abgelaufen" : days === 0 ? "heute" : `in ${days}d`
    }</span>`;
  }
  return `<article class="card" draggable="true" data-id="${app.id}">
    <div class="card-company">${escapeHtml(app.company.name)}</div>
    <div class="card-role">${escapeHtml(app.role)}</div>
    <div class="card-foot">
      <span>${app.applied_on ? formatDate(app.applied_on) : "–"}</span>
      ${deadline}
    </div>
  </article>`;
}

function attachDragHandlers() {
  document.querySelectorAll(".card").forEach((card) => {
    card.addEventListener("dragstart", (e) => {
      card.classList.add("dragging");
      e.dataTransfer.setData("text/plain", card.dataset.id);
    });
    card.addEventListener("dragend", () => card.classList.remove("dragging"));
    card.addEventListener("click", () => openDetail(card.dataset.id));
  });

  document.querySelectorAll(".column").forEach((column) => {
    column.addEventListener("dragover", (e) => {
      e.preventDefault();
      column.classList.add("dragover");
    });
    column.addEventListener("dragleave", () => column.classList.remove("dragover"));
    column.addEventListener("drop", async (e) => {
      e.preventDefault();
      column.classList.remove("dragover");
      const id = e.dataTransfer.getData("text/plain");
      await api(`/api/applications/${id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status: column.dataset.status }),
      }).catch((err) => alert(err.message));
      loadBoard();
    });
  });
}

async function loadCompanyList() {
  const apps = await api("/api/applications");
  const names = [...new Set(apps.map((a) => a.company.name))];
  el("companyList").innerHTML = names
    .map((n) => `<option value="${escapeHtml(n)}">`)
    .join("");
}

// --- Detailansicht --------------------------------------------------------

async function openDetail(id) {
  currentDetailId = id;
  const app = await api(`/api/applications/${id}`);

  el("detailRole").textContent = app.role;
  el("detailCompany").innerHTML =
    `${escapeHtml(app.company.name)} · <span class="badge ${app.status}">${STATUS_LABELS[app.status]}</span>`;

  renderTimeline(app);
  renderInfo(app);
  await renderMatch(app);

  switchTab("match");
  el("detailModal").classList.remove("hidden");
}

async function renderMatch(app) {
  const panel = el("tab-match");
  if (!app.job_description) {
    panel.innerHTML =
      '<p class="empty">Kein Stellenanzeigen-Text hinterlegt.<br>Über "Bearbeiten" den Text einfügen, dann wird der Abgleich berechnet.</p>';
    return;
  }

  const result = await api(`/api/applications/${app.id}/match`);
  const color =
    result.score >= 70 ? "var(--angebot)" : result.score >= 40 ? "var(--gespraech)" : "var(--absage)";

  panel.innerHTML = `
    <div class="score-ring">
      <div class="ring" style="background: conic-gradient(${color} ${result.score}%, var(--panel-2) 0); color:${color}">
        <div style="background:var(--panel); width:64px; height:64px; border-radius:50%; display:grid; place-items:center">
          ${result.score}%
        </div>
      </div>
      <div>
        <strong>${result.matched.length} von ${result.matched.length + result.missing.length}</strong>
        geforderten Technologien abgedeckt
        <div class="sub">Erkannt aus dem Anzeigentext, abgeglichen mit deinem Skill-Profil.</div>
      </div>
    </div>
    <div class="match-group">
      <h4>Du bringst mit (${result.matched.length})</h4>
      <div class="chips">${
        result.matched
          .map(
            (m) =>
              `<span class="chip ok">${escapeHtml(m.skill)}<span class="count">${m.occurrences}×</span></span>`
          )
          .join("") || '<p class="empty">Keine Überschneidung gefunden.</p>'
      }</div>
    </div>
    <div class="match-group">
      <h4>Fehlt dir (${result.missing.length})</h4>
      <div class="chips">${
        result.missing.map((m) => `<span class="chip miss">${escapeHtml(m)}</span>`).join("") ||
        '<p class="empty">Nichts – du deckst alle erkannten Anforderungen ab.</p>'
      }</div>
    </div>
    ${
      result.unknown_terms.length
        ? `<div class="match-group">
             <h4>Häufige Begriffe ohne Zuordnung</h4>
             <div class="chips">${result.unknown_terms
               .map((t) => `<span class="chip">${escapeHtml(t)}</span>`)
               .join("")}</div>
           </div>`
        : ""
    }`;
}

function renderTimeline(app) {
  el("tab-timeline").innerHTML = app.events.length
    ? `<ul class="timeline">${app.events
        .slice()
        .reverse()
        .map(
          (e) => `<li>
            <div class="when">${new Date(e.created_at).toLocaleString("de-CH")}</div>
            <div class="what">${
              e.from_status
                ? `${STATUS_LABELS[e.from_status]} → <span class="badge ${e.to_status}">${STATUS_LABELS[e.to_status]}</span>`
                : `<span class="badge ${e.to_status}">${STATUS_LABELS[e.to_status]}</span>`
            }</div>
            ${e.note ? `<div class="note">${escapeHtml(e.note)}</div>` : ""}
          </li>`
        )
        .join("")}</ul>`
    : '<p class="empty">Noch keine Statuswechsel.</p>';
}

function renderInfo(app) {
  const rows = [
    ["Firma", escapeHtml(app.company.name)],
    ["Rolle", escapeHtml(app.role)],
    ["Status", STATUS_LABELS[app.status]],
    ["Beworben am", formatDate(app.applied_on)],
    ["Deadline", formatDate(app.deadline)],
    ["Link", app.url ? `<a href="${escapeHtml(app.url)}" target="_blank" rel="noopener">Stelle öffnen</a>` : "–"],
    ["Notizen", app.notes ? escapeHtml(app.notes) : "–"],
  ];
  el("tab-info").innerHTML = rows
    .map(([k, v]) => `<div class="info-row"><span class="k">${k}</span><span>${v}</span></div>`)
    .join("");
}

function switchTab(name) {
  document.querySelectorAll(".tab").forEach((t) =>
    t.classList.toggle("active", t.dataset.tab === name)
  );
  ["match", "timeline", "info"].forEach((t) =>
    el(`tab-${t}`).classList.toggle("hidden", t !== name)
  );
}

document.querySelectorAll(".tab").forEach((tab) =>
  tab.addEventListener("click", () => switchTab(tab.dataset.tab))
);
el("detailClose").addEventListener("click", () => el("detailModal").classList.add("hidden"));

el("detailDelete").addEventListener("click", async () => {
  if (!confirm("Bewerbung wirklich löschen?")) return;
  await api(`/api/applications/${currentDetailId}`, { method: "DELETE" });
  el("detailModal").classList.add("hidden");
  loadBoard();
});

el("detailEdit").addEventListener("click", async () => {
  const app = await api(`/api/applications/${currentDetailId}`);
  el("detailModal").classList.add("hidden");
  openForm(app);
});

// --- Formular -------------------------------------------------------------

function openForm(app) {
  el("formTitle").textContent = app ? "Bewerbung bearbeiten" : "Bewerbung hinzufügen";
  el("appId").value = app?.id || "";
  el("company_name").value = app?.company?.name || "";
  el("role").value = app?.role || "";
  el("url").value = app?.url || "";
  el("status").value = app?.status || "entwurf";
  el("applied_on").value = app?.applied_on || "";
  el("deadline").value = app?.deadline || "";
  el("job_description").value = app?.job_description || "";
  el("notes").value = app?.notes || "";
  el("formError").classList.add("hidden");
  el("formModal").classList.remove("hidden");
  el("company_name").focus();
}

el("addBtn").addEventListener("click", () => openForm(null));
el("formCancel").addEventListener("click", () => el("formModal").classList.add("hidden"));

el("appForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const id = el("appId").value;
  const payload = {
    company_name: el("company_name").value.trim(),
    role: el("role").value.trim(),
    url: el("url").value.trim() || null,
    status: el("status").value,
    applied_on: el("applied_on").value || null,
    deadline: el("deadline").value || null,
    job_description: el("job_description").value.trim() || null,
    notes: el("notes").value.trim() || null,
  };

  try {
    await api(id ? `/api/applications/${id}` : "/api/applications", {
      method: id ? "PUT" : "POST",
      body: JSON.stringify(payload),
    });
    el("formModal").classList.add("hidden");
    loadBoard();
  } catch (err) {
    const error = el("formError");
    error.textContent = err.message;
    error.classList.remove("hidden");
  }
});

// --- Skill-Profil ---------------------------------------------------------

async function loadSkills() {
  const skills = await api("/api/skills");
  el("skillList").innerHTML = skills.length
    ? skills
        .map(
          (s) =>
            `<span class="chip">${escapeHtml(s.name)}<span class="x" data-skill="${s.id}">×</span></span>`
        )
        .join("")
    : '<p class="empty">Noch keine Skills erfasst.</p>';

  document.querySelectorAll("[data-skill]").forEach((x) =>
    x.addEventListener("click", async () => {
      await api(`/api/skills/${x.dataset.skill}`, { method: "DELETE" });
      loadSkills();
    })
  );
}

el("skillsBtn").addEventListener("click", async () => {
  await loadSkills();
  el("skillModal").classList.remove("hidden");
});
el("skillClose").addEventListener("click", () => el("skillModal").classList.add("hidden"));

el("skillForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const error = el("skillError");
  try {
    await api("/api/skills", {
      method: "POST",
      body: JSON.stringify({
        name: el("skillName").value.trim(),
        category: el("skillCategory").value.trim() || null,
      }),
    });
    el("skillName").value = "";
    el("skillCategory").value = "";
    error.classList.add("hidden");
    loadSkills();
  } catch (err) {
    error.textContent = err.message;
    error.classList.remove("hidden");
  }
});

document.querySelectorAll(".modal").forEach((modal) =>
  modal.addEventListener("click", (e) => {
    if (e.target === modal) modal.classList.add("hidden");
  })
);

el("search").addEventListener("input", loadBoard);

loadBoard();

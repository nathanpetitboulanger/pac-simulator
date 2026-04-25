const $ = (id) => document.getElementById(id);

const api = async (method, path, body) => {
  const opts = { method, headers: { "Content-Type": "application/json" } };
  if (body) opts.body = JSON.stringify(body);
  const r = await fetch(`/api${path}`, opts);
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.detail || `${r.status} ${r.statusText}`);
  return data;
};

const collectSmtp = () => ({
  host: $("smtp-host").value.trim(),
  port: parseInt($("smtp-port").value, 10),
  username: $("smtp-user").value,
  password: $("smtp-pass").value,
  use_tls: $("smtp-tls").checked,
  use_starttls: $("smtp-starttls").checked,
});

const setStatus = (el, msg, kind = "") => {
  el.className = `status ${kind}`;
  el.textContent = msg;
};

// --- Templates dropdown ---
async function loadTemplates() {
  const data = await api("GET", "/templates");
  const sel = $("preview-template");
  const cat = $("preview-category").value;
  sel.innerHTML = '<option value="">— aléatoire —</option>';
  for (const t of data[cat]) {
    const opt = document.createElement("option");
    opt.value = t.name;
    opt.textContent = t.name;
    sel.appendChild(opt);
  }
}
$("preview-category").addEventListener("change", loadTemplates);

// --- Preview ---
$("preview-btn").addEventListener("click", async () => {
  const out = $("preview-out");
  out.textContent = "Génération…";
  try {
    const body = { category: $("preview-category").value };
    const tpl = $("preview-template").value;
    if (tpl) body.template = tpl;
    const draft = await api("POST", "/preview", body);
    out.innerHTML = "";
    const meta = document.createElement("div");
    meta.className = "meta";
    meta.textContent = `[${draft.category}] template=${draft.template_name}`;
    const h = document.createElement("h3");
    h.textContent = draft.subject;
    const pre = document.createElement("div");
    pre.textContent = draft.body;
    out.appendChild(meta);
    out.appendChild(h);
    out.appendChild(pre);
  } catch (e) {
    out.textContent = "Erreur : " + e.message;
  }
});

// --- Ratio slider live label ---
$("pac-ratio").addEventListener("input", (e) => {
  $("ratio-out").textContent = e.target.value;
});

// --- Simulate ---
$("run-btn").addEventListener("click", async () => {
  const btn = $("run-btn");
  const status = $("run-status");
  btn.disabled = true;
  setStatus(status, "Lancement…");
  try {
    const payload = {
      smtp: collectSmtp(),
      from_email: $("from-email").value.trim(),
      target_email: $("target-email").value.trim(),
      count_min: parseInt($("count-min").value, 10),
      count_max: parseInt($("count-max").value, 10),
      pac_ratio: parseInt($("pac-ratio").value, 10) / 100,
    };
    const res = await api("POST", "/simulate", payload);
    setStatus(status, `Job #${res.job_id} lancé (${res.count} mails). Suivi dans Historique.`, "ok");
    refreshJobs();
    pollJob(res.job_id);
  } catch (e) {
    setStatus(status, "Erreur : " + e.message, "error");
  } finally {
    btn.disabled = false;
  }
});

// --- Jobs ---
const jobsEl = () => $("jobs");
$("refresh-jobs").addEventListener("click", () => refreshJobs());

async function refreshJobs() {
  try {
    const jobs = await api("GET", "/jobs?limit=20");
    const container = jobsEl();
    container.innerHTML = "";
    for (const job of jobs) {
      container.appendChild(renderJob(job));
    }
  } catch (e) {
    jobsEl().textContent = "Erreur : " + e.message;
  }
}

function renderJob(job) {
  const det = document.createElement("details");
  det.className = "job";
  det.dataset.jobId = job.id;
  const sum = document.createElement("summary");
  sum.innerHTML =
    `<b>#${job.id}</b> ${new Date(job.created_at).toLocaleString()} ` +
    `→ ${job.target_email} · ${job.count} mails ` +
    `<span class="badge ${job.status}">${job.status}</span> ` +
    `<span class="badge sent">sent ${job.sent_count}</span> ` +
    `<span class="badge failed">failed ${job.failed_count}</span>`;
  det.appendChild(sum);
  const body = document.createElement("div");
  body.className = "job-body";
  det.appendChild(body);
  det.addEventListener("toggle", async () => {
    if (det.open && !body.dataset.loaded) {
      await loadJobDetail(job.id, body);
    }
  });
  return det;
}

async function loadJobDetail(jobId, body) {
  body.textContent = "Chargement…";
  try {
    const data = await api("GET", `/jobs/${jobId}`);
    body.innerHTML = "";
    if (!data.emails.length) {
      body.textContent = "(aucun mail enregistré)";
      return;
    }
    for (const e of data.emails) {
      const row = document.createElement("div");
      row.className = "email-row";
      row.innerHTML =
        `<span class="badge ${e.status}">${e.status}</span>` +
        `<span class="badge ${e.category}">${e.category}</span>` +
        `<span title="${e.template_name}">${e.subject}</span>` +
        `<span>${e.template_name}</span>`;
      body.appendChild(row);
    }
    body.dataset.loaded = "1";
  } catch (err) {
    body.textContent = "Erreur : " + err.message;
  }
}

async function pollJob(jobId) {
  for (let i = 0; i < 600; i++) {
    await new Promise((r) => setTimeout(r, 1000));
    try {
      const jobs = await api("GET", "/jobs?limit=20");
      const j = jobs.find((x) => x.id === jobId);
      if (j) {
        const det = document.querySelector(`details[data-job-id="${jobId}"]`);
        if (det) {
          const newDet = renderJob(j);
          newDet.open = det.open;
          det.replaceWith(newDet);
        } else {
          refreshJobs();
        }
        if (j.status === "done" || j.status === "error") return;
      }
    } catch {
      // ignore transient errors
    }
  }
}

// --- Init ---
loadTemplates();
refreshJobs();

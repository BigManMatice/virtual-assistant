(function () {
  const savedTheme = localStorage.getItem("nova-theme");
  const preferredTheme = window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
  document.documentElement.dataset.theme = savedTheme || preferredTheme;

  const state = {
    snapshot: null,
    socket: null,
  };

  const $ = (selector, scope = document) => scope.querySelector(selector);
  const $$ = (selector, scope = document) => [...scope.querySelectorAll(selector)];

  function escapeHtml(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  function initials(name) {
    return name
      .split(" ")
      .map((part) => part[0])
      .join("")
      .slice(0, 2)
      .toUpperCase();
  }

  function timeLabel(value) {
    if (!value) return "unknown";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "unknown";
    return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }

  function toast(message, error = false) {
    const node = document.createElement("div");
    node.className = `toast${error ? " error" : ""}`;
    node.textContent = message;
    $("#toast-region").appendChild(node);
    setTimeout(() => node.remove(), 4200);
  }

  async function api(path, options = {}) {
    const response = await fetch(path, {
      ...options,
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    });
    if (!response.ok) {
      const body = await response.json().catch(() => ({ detail: "Request failed" }));
      throw new Error(body.detail || "Request failed");
    }
    return response.json();
  }

  function setText(selector, value) {
    const node = $(selector);
    if (node) node.textContent = value;
  }

  function render(snapshot) {
    state.snapshot = snapshot;
    const runtime = snapshot.runtime || {};
    const stats = snapshot.stats || {};
    const runtimeLabel = runtime.state === "paused"
      ? "Paused"
      : runtime.state === "offline"
        ? "Emergency stopped"
        : "Online";
    setText("#runtime-state", runtimeLabel);
    setText("#nova-status-label", runtimeLabel);
    setText("#active-missions", stats.active_missions ?? 0);
    setText("#active-agents", stats.active_agents ?? 0);
    setText("#connected-devices", stats.connected_devices ?? 0);
    setText("#pending-approvals", stats.pending_approvals ?? 0);
    setText("#agent-count", snapshot.agents?.length ?? 0);
    setText("#approval-count", snapshot.approvals?.length ?? 0);

    const pauseButton = $("#pause-button");
    pauseButton.classList.toggle("paused", Boolean(runtime.paused));
    pauseButton.setAttribute("aria-label", runtime.paused ? "Resume NOVA" : "Pause NOVA");

    renderMissions(snapshot);
    renderAgents(snapshot);
    renderApprovals(snapshot);
    renderModels(snapshot);
    renderActivity(snapshot);
  }

  function renderMissions(snapshot) {
    const missions = snapshot.missions || [];
    const list = $("#mission-list");
    if (!missions.length) {
      list.innerHTML = '<div class="empty-state">No missions are recorded.</div>';
    } else {
      list.innerHTML = missions.slice(0, 6).map((mission) => {
        const percent = mission.task_count
          ? Math.round((mission.completed_tasks / mission.task_count) * 100)
          : 0;
        return `
          <article class="mission-row">
            <div>
              <strong>${escapeHtml(mission.title)}</strong>
              <span>${mission.completed_tasks}/${mission.task_count} tasks · ${escapeHtml(mission.priority)} priority</span>
              <div class="mission-progress"><span style="width:${percent}%"></span></div>
            </div>
            <span class="state-chip ${escapeHtml(mission.status)}">${escapeHtml(mission.status)}</span>
          </article>
        `;
      }).join("");
    }

    $("#missions-full").innerHTML = missions.length
      ? missions.map((mission) => `
          <div class="table-row">
            <strong>${escapeHtml(mission.title)}</strong>
            <span>${escapeHtml(mission.status)}</span>
            <span>${mission.completed_tasks}/${mission.task_count} tasks</span>
            <button class="mini-button" data-mission-action="pause" data-mission-id="${mission.id}">Pause</button>
          </div>
        `).join("")
      : '<div class="table-row"><strong>No missions</strong><span>Idle</span><span>0 tasks</span></div>';
  }

  function renderAgents(snapshot) {
    const agents = snapshot.agents || [];
    $("#agent-list").innerHTML = agents.slice(0, 5).map((agent) => `
      <article class="agent-row">
        <div class="agent-avatar">${initials(agent.name)}</div>
        <div>
          <strong>${escapeHtml(agent.name)}</strong>
          <span>${escapeHtml(agent.task || agent.department)}</span>
        </div>
        <span class="state-chip ${escapeHtml(agent.status)}">${escapeHtml(agent.status)}</span>
      </article>
    `).join("");

    $("#agents-full").innerHTML = agents.map((agent) => `
      <article class="full-card">
        <span class="count-badge">${initials(agent.name)}</span>
        <h3>${escapeHtml(agent.name)}</h3>
        <p>${escapeHtml(agent.department)} · ${escapeHtml(agent.role)}</p>
        <p>Model: ${escapeHtml(agent.model)}</p>
        <p>Task: ${escapeHtml(agent.task || "No active task")}</p>
        <span class="state-chip ${escapeHtml(agent.status)}">${escapeHtml(agent.status)}</span>
        <div class="card-actions">
          <button class="mini-button" data-agent-action="pause">Pause</button>
          <button class="mini-button" data-agent-action="restart">Restart</button>
        </div>
      </article>
    `).join("");
  }

  function renderApprovals(snapshot) {
    const approvals = snapshot.approvals || [];
    $("#approval-list").innerHTML = approvals.length
      ? approvals.slice(0, 4).map((approval) => `
          <article class="approval-row">
            <strong>${escapeHtml(approval.summary)}</strong>
            <span class="state-chip ${escapeHtml(approval.risk)}">${escapeHtml(approval.risk)}</span>
            <div class="approval-actions">
              <button class="mini-button approve" data-approval="${approval.id}" data-task="${approval.task_id}" data-decision="approve">Approve</button>
              <button class="mini-button reject" data-approval="${approval.id}" data-task="${approval.task_id}" data-decision="reject">Reject</button>
            </div>
          </article>
        `).join("")
      : '<div class="approval-row"><strong>No pending approvals</strong></div>';
  }

  function renderModels(snapshot) {
    const models = snapshot.models || {};
    setText("#provider-status", models.status === "online" ? "Online" : "Offline");
    $("#model-summary").innerHTML = `
      <strong>${escapeHtml(models.provider || "Ollama")}</strong>
      <dl>
        <dt>Supervisor</dt><dd>${escapeHtml(models.supervisor_model || "unknown")}</dd>
        <dt>Subagent</dt><dd>${escapeHtml(models.subagent_model || "unknown")}</dd>
        <dt>Paid providers</dt><dd>${models.paid_enabled ? "Enabled" : "Disabled"}</dd>
        <dt>Local models</dt><dd>${models.models?.length ?? 0}</dd>
      </dl>
    `;
    $("#models-full").innerHTML = `
      <article class="full-card">
        <span class="provider-state">${escapeHtml(models.status || "unknown")}</span>
        <h3>${escapeHtml(models.supervisor_model || "Supervisor model")}</h3>
        <p>Role: Supervisor / synthesis</p>
        <p>Provider: ${escapeHtml(models.provider || "Ollama")}</p>
        <div class="card-actions"><button class="mini-button" data-model-action="test">Test connection</button></div>
      </article>
      <article class="full-card">
        <span class="provider-state">${escapeHtml(models.status || "unknown")}</span>
        <h3>${escapeHtml(models.subagent_model || "Subagent model")}</h3>
        <p>Role: Planning / implementation / review</p>
        <p>Provider: ${escapeHtml(models.provider || "Ollama")}</p>
        <div class="card-actions"><button class="mini-button" data-model-action="test">Test connection</button></div>
      </article>
    `;
  }

  function renderActivity(snapshot) {
    const activity = snapshot.activity || [];
    $("#activity-list").innerHTML = activity.length
      ? activity.slice(0, 7).map((event) => `
          <article class="activity-row">
            <i></i>
            <div>
              <strong>${escapeHtml(event.event_type)}</strong>
              <span>${escapeHtml(event.actor)} · ${escapeHtml(event.result)}</span>
            </div>
            <time>${timeLabel(event.timestamp)}</time>
          </article>
        `).join("")
      : '<div class="activity-row"><i></i><div><strong>No recent activity</strong></div></div>';

    $("#activity-full").innerHTML = activity.length
      ? activity.map((event) => `
          <div class="table-row">
            <strong>${escapeHtml(event.event_type)}</strong>
            <span>${escapeHtml(event.actor)}</span>
            <span>${escapeHtml(event.target || "system")}</span>
            <time>${timeLabel(event.timestamp)}</time>
          </div>
        `).join("")
      : '<div class="table-row"><strong>No activity</strong><span>—</span><span>—</span></div>';
  }

  async function refresh() {
    try {
      const snapshot = await api("/api/v1/dashboard/overview");
      render(snapshot);
      $("#connection-label").textContent = "Live";
      $("#connection-label").className = "";
    } catch (error) {
      $("#connection-label").textContent = "Disconnected";
    }
  }

  function connectSocket() {
    const protocol = location.protocol === "https:" ? "wss:" : "ws:";
    state.socket = new WebSocket(`${protocol}//${location.host}/ws/v1/dashboard`);
    state.socket.onopen = () => { $("#connection-label").textContent = "Live"; };
    state.socket.onmessage = (event) => render(JSON.parse(event.data));
    state.socket.onclose = () => {
      $("#connection-label").textContent = "Reconnecting";
      setTimeout(connectSocket, 3000);
    };
  }

  function openView(name) {
    $$(".view").forEach((view) => view.classList.toggle("active", view.dataset.page === name));
    $$(".nav-item").forEach((item) => item.classList.toggle("active", item.dataset.view === name));
    const label = name === "overview"
      ? "Overview"
      : name.charAt(0).toUpperCase() + name.slice(1);
    setText("#page-title", label);
    $("#sidebar").classList.remove("open");
  }

  async function submitChat(message) {
    if (!message.trim()) return;
    const language = $("#chat-language").value;
    const chat = $("#chat-messages");
    chat.insertAdjacentHTML("beforeend", `<div class="chat-message user"><span>You</span><p>${escapeHtml(message)}</p></div>`);
    $("#chat-input").value = "";
    try {
      const result = await api("/api/v1/dashboard/chat", {
        method: "POST",
        body: JSON.stringify({ message, language }),
      });
      chat.insertAdjacentHTML("beforeend", `<div class="chat-message nova"><span>NOVA · ${escapeHtml(result.model)}</span><p>${escapeHtml(result.response)}</p></div>`);
      chat.scrollTop = chat.scrollHeight;
    } catch (error) {
      toast(error.message, true);
    }
  }

  $$(".nav-item").forEach((item) => item.addEventListener("click", () => openView(item.dataset.view)));
  $$("[data-open-view]").forEach((button) => button.addEventListener("click", () => openView(button.dataset.openView)));

  $("#menu-button").addEventListener("click", () => $("#sidebar").classList.toggle("open"));

  const themeToggle = $("#theme-toggle");
  function syncThemeButton() {
    const light = document.documentElement.dataset.theme === "light";
    themeToggle.setAttribute("aria-pressed", String(light));
  }
  syncThemeButton();
  themeToggle.addEventListener("click", () => {
    const nextTheme = document.documentElement.dataset.theme === "light" ? "dark" : "light";
    document.documentElement.dataset.theme = nextTheme;
    localStorage.setItem("nova-theme", nextTheme);
    syncThemeButton();
  });

  $("#pause-button").addEventListener("click", async () => {
    try {
      const runtime = state.snapshot?.runtime;
      const result = runtime?.paused
        ? await api("/api/v1/dashboard/resume", { method: "POST" })
        : await api("/api/v1/dashboard/pause", { method: "POST" });
      toast(result.emergency_stopped ? "Emergency stop active" : (result.paused ? "NOVA paused" : "NOVA resumed"));
      await refresh();
    } catch (error) {
      toast(error.message, true);
    }
  });

  $("#emergency-stop").addEventListener("click", async () => {
    try {
      await api("/api/v1/dashboard/emergency-stop", { method: "POST" });
      toast("Emergency stop active", true);
      await refresh();
    } catch (error) {
      toast(error.message, true);
    }
  });

  document.addEventListener("click", async (event) => {
    const approvalButton = event.target.closest("[data-approval]");
    if (approvalButton) {
      const taskId = approvalButton.dataset.task;
      try {
        await api(`/api/v1/tasks/${taskId}/approve`, {
          method: "POST",
          body: JSON.stringify({
            decision: approvalButton.dataset.decision,
            reason: "Decision made from NOVA dashboard",
          }),
        });
        toast(`Approval ${approvalButton.dataset.decision}d`);
        await refresh();
      } catch (error) {
        toast(error.message, true);
      }
      return;
    }

    const missionButton = event.target.closest("[data-mission-action]");
    if (missionButton) {
      try {
        await api(`/api/v1/missions/${missionButton.dataset.missionId}/${missionButton.dataset.missionAction}`, { method: "POST" });
        toast("Mission control updated");
        await refresh();
      } catch (error) {
        toast(error.message, true);
      }
    }
  });

  $("#chat-form").addEventListener("submit", (event) => {
    event.preventDefault();
    submitChat($("#chat-input").value);
  });

  $("#command-submit").addEventListener("click", () => {
    const input = $("#command-input");
    openView("chat");
    $("#chat-input").value = input.value;
    submitChat(input.value);
    input.value = "";
  });
  $("#command-input").addEventListener("keydown", (event) => {
    if (event.key === "Enter") $("#command-submit").click();
  });

  refresh();
  connectSocket();
})();

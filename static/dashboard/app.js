(function () {
  const savedTheme = localStorage.getItem("nova-theme");
  const preferredTheme = window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
  document.documentElement.dataset.theme = savedTheme || preferredTheme;

  const state = {
    snapshot: null,
    socket: null,
    currentMissionId: null,
    loaded: false,
    reconnecting: false,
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

  class NovaVoiceInterface {
    constructor() {
      this.panel = $("#voice-console");
      this.core = $("#nova-core");
      this.canvas = $("#voice-waveform");
      this.recognition = null;
      this.micStream = null;
      this.audioContext = null;
      this.analyser = null;
      this.waveAnimation = null;
      this.muted = false;
      this.active = false;
      this.state = "idle";
      this.continuous = true;
      this.wakeEnabled = true;
      this.awake = true;
      this.recognitionAvailable = false;
      this.mediaRecorder = null;
      this.recordedChunks = [];
      this.segmentTimer = null;
      this.idleTimer = null;
      this.fallbackRecording = false;
      this.initializeRecognition();
    }

    initializeRecognition() {
      const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!Recognition) {
        this.recognitionAvailable = false;
        setText("#microphone-status", "Server transcription fallback");
        return;
      }
      this.recognitionAvailable = true;
      this.recognition = new Recognition();
      this.recognition.continuous = true;
      this.recognition.interimResults = true;
      this.recognition.maxAlternatives = 1;

      this.recognition.onstart = () => {
        setText("#microphone-status", "Microphone listening");
        this.setState("listening");
      };
      this.recognition.onresult = (event) => {
        let interim = "";
        let finalText = "";
        for (let index = event.resultIndex; index < event.results.length; index += 1) {
          const transcript = event.results[index][0].transcript;
          if (event.results[index].isFinal) finalText += transcript;
          else interim += transcript;
        }
        setText(
          "#voice-transcription",
          (finalText || interim).trim() || "Listening..."
        );
        if (finalText.trim()) {
          this.processRecognizedText(finalText.trim());
        }
      };
      this.recognition.onerror = (event) => {
        if (event.error === "aborted") return;
        const message = event.error === "not-allowed"
          ? "Microphone permission was denied."
          : `Speech recognition error: ${event.error}`;
        this.setError(message);
      };
      this.recognition.onend = () => {
        if (
          this.active &&
          this.continuous &&
          !this.muted &&
          ["idle", "listening"].includes(this.state)
        ) {
          window.setTimeout(() => this.startRecognition(), 250);
        }
      };
    }

    setState(stateName) {
      this.state = stateName;
      if (stateName === "offline") {
        this.active = false;
        this.stopMicrophone(false);
        try {
          window.speechSynthesis?.cancel();
        } catch (error) {
          // Speech synthesis may already be stopped.
        }
      }
      this.core.dataset.state = stateName;
      this.core.setAttribute("aria-label", `NOVA Core state: ${stateName}`);
      setText("#nova-core-state", stateName);
      setText("#voice-state-label", stateName);
      window.dispatchEvent(new CustomEvent("nova:voice-state", {
        detail: { state: stateName },
      }));
    }

    setError(message) {
      this.setState("error");
      setText("#microphone-status", "Microphone unavailable");
      setText("#voice-response", message);
      this.stopMicrophone(false);
    }

    processRecognizedText(text) {
      const normalized = text.toLowerCase().trim();
      const wakeWord = ($("#voice-wake-word").value || "hey nova").toLowerCase().trim();
      const sleepWord = ($("#voice-sleep-word").value || "go to sleep").toLowerCase().trim();

      if (normalized.includes(sleepWord) && this.awake) {
        this.goToSleep();
        return;
      }

      if (!this.awake) {
        if (normalized.includes(wakeWord) || normalized.includes("nova")) {
          this.awake = true;
          setText("#microphone-status", "Wake word detected");
          setText("#voice-transcription", text);
          this.resetIdleTimer();
          const stripped = normalized
            .replace(wakeWord, "")
            .replace(/\bnova\b/gi, "")
            .trim();
          if (stripped) this.submitRecognizedText(stripped);
        }
        return;
      }

      this.submitRecognizedText(text);
      this.resetIdleTimer();
    }

    submitRecognizedText(text) {
      this.setState("transcribing");
      this.sendMessage(text);
    }

    resetIdleTimer() {
      if (this.idleTimer) window.clearTimeout(this.idleTimer);
      const seconds = Number.parseInt($("#voice-auto-sleep").value, 10) || 45;
      this.idleTimer = window.setTimeout(() => {
        if (this.active) this.goToSleep();
      }, seconds * 1000);
    }

    goToSleep() {
      if (this.idleTimer) window.clearTimeout(this.idleTimer);
      this.idleTimer = null;
      this.awake = false;
      this.setState("idle");
      setText("#microphone-status", "Wake-word listening");
      setText("#voice-transcription", `Say "${$("#voice-wake-word").value || "hey nova"}" to wake NOVA.`);
      try {
        window.speechSynthesis?.cancel();
      } catch (error) {
        // Speech synthesis may already be stopped.
      }
    }

    async start() {
      if (!navigator.mediaDevices?.getUserMedia) {
        this.setError("Microphone input is not available in this browser.");
        return;
      }
      if (!this.recognition) {
        this.setError("Speech recognition is not supported in this browser.");
        return;
      }
      if (this.active) {
        this.interrupt();
        return;
      }
      this.panel.hidden = false;
      this.active = true;
      this.awake = true;
      this.continuous = $("#voice-continuous").checked;
      setText("#voice-transcription", "Listening...");
      setText("#voice-response", "Waiting for input.");

      try {
        this.micStream = await navigator.mediaDevices.getUserMedia({
          audio: {
            echoCancellation: true,
            noiseSuppression: true,
            autoGainControl: true,
          },
        });
        setText("#microphone-status", "Microphone ready");
        await this.startAmplitudeMonitor();
        if (this.recognitionAvailable) {
          this.startRecognition();
        } else {
          this.startMediaRecorder();
        }
      } catch (error) {
        this.setError(
          error?.name === "NotAllowedError"
            ? "Microphone permission was denied."
            : "Could not start microphone input."
        );
      }
    }

    startRecognition() {
      if (!this.active || this.muted || !this.recognition) return;
      try {
        this.recognition.lang = $("#voice-language").value === "nl" ? "nl-NL" : "en-US";
        this.recognition.start();
      } catch (error) {
        if (error?.name !== "InvalidStateError") {
          this.setError("Could not start speech recognition.");
        }
      }
    }

    async startAmplitudeMonitor() {
      this.audioContext = this.audioContext || new (window.AudioContext || window.webkitAudioContext)();
      await this.audioContext.resume();
      const source = this.audioContext.createMediaStreamSource(this.micStream);
      this.analyser = this.audioContext.createAnalyser();
      this.analyser.fftSize = 256;
      source.connect(this.analyser);
      const samples = new Uint8Array(this.analyser.frequencyBinCount);
      const canvasContext = this.canvas.getContext("2d");

      const draw = () => {
        if (!this.active) return;
        this.analyser.getByteTimeDomainData(samples);
        let total = 0;
        for (const sample of samples) {
          const normalized = (sample - 128) / 128;
          total += normalized * normalized;
        }
        const rms = Math.sqrt(total / samples.length);

        const width = this.canvas.width;
        const height = this.canvas.height;
        canvasContext.clearRect(0, 0, width, height);
        canvasContext.strokeStyle = getComputedStyle(document.documentElement)
          .getPropertyValue("--nova-cyan").trim();
        canvasContext.lineWidth = 1.5;
        canvasContext.beginPath();
        for (let index = 0; index < samples.length; index += 1) {
          const x = (index / (samples.length - 1)) * width;
          const y = height / 2 + ((samples[index] - 128) / 128) * height * 0.42;
          if (index === 0) canvasContext.moveTo(x, y);
          else canvasContext.lineTo(x, y);
        }
        canvasContext.stroke();
        if (rms > 0.03) this.core.style.setProperty("--voice-amplitude", Math.min(rms * 4, 1).toFixed(2));
        this.waveAnimation = requestAnimationFrame(draw);
      };
      draw();
    }

    startMediaRecorder() {
      if (!("MediaRecorder" in window) || !this.micStream) {
        this.setError("Audio recording fallback is not supported in this browser.");
        return;
      }

      const mimeType = [
        "audio/webm;codecs=opus",
        "audio/webm",
        "audio/ogg",
      ].find((candidate) => MediaRecorder.isTypeSupported(candidate));
      this.recordedChunks = [];
      this.mediaRecorder = new MediaRecorder(
        this.micStream,
        mimeType ? { mimeType } : undefined
      );
      this.mediaRecorder.ondataavailable = (event) => {
        if (event.data?.size) this.recordedChunks.push(event.data);
      };
      this.mediaRecorder.onstop = async () => {
        if (!this.active || this.recordedChunks.length === 0) return;
        const blob = new Blob(this.recordedChunks, {
          type: this.mediaRecorder.mimeType || "audio/webm",
        });
        this.recordedChunks = [];
        if (blob.size < 1000) {
          this.startNextMediaSegment();
          return;
        }
        await this.transcribeAudioBlob(blob);
        this.startNextMediaSegment();
      };
      this.startNextMediaSegment();
    }

    startNextMediaSegment() {
      if (!this.active || this.muted || this.mediaRecorder === null) return;
      try {
        this.mediaRecorder.start();
        window.clearTimeout(this.segmentTimer);
        this.segmentTimer = window.setTimeout(() => {
          if (this.mediaRecorder?.state === "recording") {
            this.mediaRecorder.stop();
          }
        }, 6000);
      } catch (error) {
        this.setError("Could not record microphone audio.");
      }
    }

    async transcribeAudioBlob(blob) {
      this.setState("transcribing");
      setText("#voice-transcription", "Transcribing microphone audio...");
      const extension = blob.type.includes("ogg") ? "ogg" : "webm";
      try {
        const response = await fetch("/api/v1/dashboard/voice/transcribe", {
          method: "POST",
          headers: {
            "Content-Type": blob.type || "audio/webm",
            "X-Audio-Extension": extension,
          },
          body: blob,
        });
        if (!response.ok) {
          const body = await response.json().catch(() => ({ detail: "Transcription failed" }));
          throw new Error(body.detail || "Transcription failed");
        }
        const result = await response.json();
        const text = (result.text || "").trim();
        if (text) this.processRecognizedText(text);
      } catch (error) {
        this.setError(error.message || "Could not transcribe microphone audio.");
      }
    }

    stopAmplitudeMonitor() {
      if (this.waveAnimation) cancelAnimationFrame(this.waveAnimation);
      this.waveAnimation = null;
      const canvasContext = this.canvas?.getContext("2d");
      if (canvasContext) canvasContext.clearRect(0, 0, this.canvas.width, this.canvas.height);
    }

    stopMicrophone(stopRecognition = true) {
      if (this.segmentTimer) window.clearTimeout(this.segmentTimer);
      this.segmentTimer = null;
      if (this.mediaRecorder?.state === "recording") {
        try {
          this.mediaRecorder.stop();
        } catch (error) {
          // Recorder may already be stopped.
        }
      }
      if (stopRecognition && this.recognition) {
        try {
          this.recognition.stop();
        } catch (error) {
          // Recognition may already be stopped.
        }
      }
      this.micStream?.getTracks().forEach((track) => track.stop());
      this.micStream = null;
      this.stopAmplitudeMonitor();
      setText("#microphone-status", "Microphone idle");
    }

    async sendMessage(message) {
      this.setState("thinking");
      setText("#voice-transcription", message);
      setText("#voice-response", "NOVA is thinking...");
      try {
        const taskLike = /(\b(plan|build|create|implement|debug|fix|test|review|analyse|analyze|research|maak|bouw|implement|analyseer|onderzoek|controleer|plan)\b)/i.test(message);
        if (taskLike) {
          const result = await api("/api/v1/dashboard/voice-mission", {
            method: "POST",
            body: JSON.stringify({
              transcript: message,
              language: $("#voice-language").value,
            }),
          });
          const taskList = result.tasks
            .map((task) => task.title)
            .slice(0, 5)
            .join("; ");
          const spokenResponse = `${result.response} ${taskList}`;
          setText("#voice-response", spokenResponse);
          history.pushState(
            { missionId: result.mission_id },
            "",
            `/missions/${result.mission_id}`
          );
          state.currentMissionId = result.mission_id;
          await refresh();
          this.speak(spokenResponse);
        } else {
          const result = await api("/api/v1/dashboard/chat", {
            method: "POST",
            body: JSON.stringify({
              message,
              language: $("#voice-language").value,
            }),
          });
          setText("#voice-response", result.response);
          this.speak(result.response);
        }
      } catch (error) {
        this.setError(error.message || "Could not reach NOVA.");
      }
    }

    speak(text) {
      if (!("speechSynthesis" in window)) {
        this.setError("Speech output is not supported in this browser.");
        return;
      }
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      const language = $("#voice-language").value;
      utterance.lang = language === "nl" ? "nl-NL" : "en-US";
      const voice = window.speechSynthesis.getVoices().find((candidate) =>
        candidate.lang?.toLowerCase().startsWith(language)
      );
      if (voice) utterance.voice = voice;
      utterance.onstart = () => {
        setText("#output-status", "Output speaking");
        this.setState("speaking");
      };
      utterance.onend = () => {
        setText("#output-status", "Output idle");
        if (!this.active) {
          this.setState("idle");
        } else if (this.continuous) {
          this.setState("listening");
          this.startRecognition();
        } else {
          this.end();
        }
      };
      utterance.onerror = () => {
        this.setError("Speech output failed.");
      };
      setText("#output-status", "Output preparing");
      window.speechSynthesis.speak(utterance);
    }

    toggleMute() {
      this.muted = !this.muted;
      this.micStream?.getAudioTracks().forEach((track) => {
        track.enabled = !this.muted;
      });
      $("#voice-mute").setAttribute("aria-pressed", String(this.muted));
      $("#voice-mute").textContent = this.muted ? "Unmute mic" : "Mute mic";
      setText("#microphone-status", this.muted ? "Microphone muted" : "Microphone listening");
      if (this.muted && this.recognition) {
        try {
          this.recognition.stop();
        } catch (error) {
          // Recognition may already be stopped.
        }
      } else if (this.active) {
        this.startRecognition();
      }
    }

    interrupt() {
      try {
        window.speechSynthesis?.cancel();
      } catch (error) {
        // Speech synthesis may already be stopped.
      }
      if (this.recognition) {
        try {
          this.recognition.stop();
        } catch (error) {
          // Recognition may already be stopped.
        }
      }
      setText("#output-status", "Output stopped");
      this.setState("interrupted");
      window.setTimeout(() => {
        if (!this.active) {
          this.setState("idle");
        } else if (this.continuous) {
          this.setState("listening");
          this.startRecognition();
        } else {
          this.setState("idle");
        }
      }, 450);
    }

    end() {
      this.active = false;
      this.continuous = false;
      try {
        window.speechSynthesis?.cancel();
      } catch (error) {
        // Speech synthesis may already be stopped.
      }
      this.stopMicrophone(true);
      setText("#output-status", "Output idle");
      this.setState("idle");
      this.panel.hidden = true;
    }
  }

  const novaVoice = new NovaVoiceInterface();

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

  function formatActivityEvent(eventType) {
    const labels = {
      mission_created: "Mission created",
      mission_planned: "Tasks planned",
      task_started: "Task started",
      task_waiting_approval: "Approval requested",
      task_failed: "Task failed",
      task_executed: "Task executed",
      approval_decision: "Approval decided",
      tool_execution: "Tool executed",
    };
    return labels[eventType] || eventType?.replaceAll("_", " ") || "System event";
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
    renderActiveMission(snapshot);
    renderNovaCore(snapshot);
    renderNetwork(snapshot);
    renderDevices(snapshot);
    renderSecurity(snapshot);
  }

  function renderActiveMission(snapshot) {
    const missions = snapshot.missions || [];
    const activeMission = missions.find((mission) =>
      ["running", "queued", "awaiting_approval", "verifying"].includes(mission.status)
    ) || missions[0] || null;
    if (!activeMission) {
      setText("#active-mission-title", "No active mission");
      setText("#active-mission-objective", "Create or start a mission to see its workflow.");
      setText("#active-mission-progress", "0%");
      setText("#active-mission-task-count", "0");
      setText("#active-mission-priority", "—");
      $("#workflow-summary").innerHTML = '<div class="empty-state">No active workflow</div>';
      return;
    }

    const tasks = (snapshot.tasks || []).filter((task) => task.mission_id === activeMission.id);
    const completed = tasks.filter((task) => task.status === "succeeded").length;
    const percent = tasks.length ? Math.round((completed / tasks.length) * 100) : 0;
    setText("#active-mission-title", activeMission.title);
    setText("#active-mission-objective", activeMission.objective);
    setText("#active-mission-progress", `${percent}%`);
    setText("#active-mission-task-count", tasks.length);
    setText("#active-mission-priority", activeMission.priority);

    const visibleTasks = tasks.slice(0, 6);
    $("#workflow-summary").innerHTML = visibleTasks.length
      ? visibleTasks.map((task) => `
          <article class="workflow-stage ${["running", "leased", "waiting_approval"].includes(task.status) ? "active" : ""}">
            <strong>${escapeHtml(task.title)}</strong>
            <span>${escapeHtml(task.status)}</span>
          </article>
        `).join("")
      : '<div class="empty-state">No tasks assigned</div>';
  }

  function renderNovaCore(snapshot) {
    const core = $("#nova-core");
    if (!core) return;
    const runtime = snapshot.runtime || {};
    const tasks = snapshot.tasks || [];
    const missions = snapshot.missions || [];
    const approvals = snapshot.approvals || [];
    let stateName = "idle";

    if (runtime.emergency_stopped) {
      stateName = "error";
    } else if (tasks.some((task) =>
      ["permanent_failure", "retryable_failure"].includes(task.status)
    )) {
      stateName = "error";
    } else if (runtime.paused || approvals.length || tasks.some((task) =>
      task.status === "waiting_approval"
    )) {
      stateName = "waiting";
    } else if (tasks.some((task) =>
      ["running", "leased"].includes(task.status)
    )) {
      stateName = "executing";
    } else if (missions.some((mission) =>
      ["planned", "queued", "verifying"].includes(mission.status)
    )) {
      stateName = "planning";
    } else if (missions.some((mission) => mission.status === "completed")) {
      stateName = "completed";
    }

    core.dataset.state = stateName;
    core.setAttribute("aria-label", `NOVA Core state: ${stateName}`);
    setText("#nova-core-state", stateName);
  }

  function renderNetwork(snapshot) {
    const agents = snapshot.agents || [];
    const networkNodes = $("#network-nodes");
    if (!networkNodes) return;
    const selected = networkNodes.dataset.selected || "";
    const visibleAgents = agents.slice(0, 6);
    networkNodes.innerHTML = visibleAgents.map((agent, index) => {
      const departmentColor = {
        Executive: "var(--accent)",
        Engineering: "var(--accent-2)",
        Quality: "var(--success)",
        Research: "var(--warning)",
        Infrastructure: "var(--danger)",
      }[agent.department] || "var(--muted)";
      const statusClass = agent.status === "working"
        ? "brain-node-working"
        : agent.status === "failed"
          ? "brain-node-failed"
          : agent.status === "blocked"
            ? "brain-node-blocked"
            : "";
      const selectedClass = selected === agent.id ? " selected" : "";
      return `
        <button class="brain-node brain-node-pos-${index} ${statusClass}${selectedClass}"
          type="button"
          data-brain-agent="${escapeHtml(agent.id)}"
          data-department="${escapeHtml(agent.department)}"
          style="--node-accent:${departmentColor}"
          aria-label="Open ${escapeHtml(agent.name)}">
          <span class="brain-node-dot">${initials(agent.name)}</span>
          <span class="brain-node-copy">
            <strong>${escapeHtml(agent.name)}</strong>
            <span>${escapeHtml(agent.status)}</span>
          </span>
        </button>
      `;
    }).join("");
  }

  function renderMissions(snapshot) {
    const missions = snapshot.missions || [];
    const missionSelect = $("#workspace-mission-select");
    if (missionSelect) {
      const current = missionSelect.value;
      missionSelect.innerHTML = missions.length
        ? missions.map((mission) =>
            `<option value="${mission.id}">${escapeHtml(mission.title)}</option>`
          ).join("")
        : '<option value="">No missions</option>';
      if (current && missions.some((mission) => mission.id === current)) {
        missionSelect.value = current;
      } else if (missions.length) {
        missionSelect.value = missions[0].id;
        state.currentMissionId = missions[0].id;
      }
    }
    const list = $("#mission-list");
    if (!missions.length) {
      list.innerHTML = '<button type="button" class="mission-empty-card" data-open-mission-create><strong>No missions are recorded</strong><span>Create a mission with a prompt →</span></button>';
    } else {
      list.innerHTML = missions.slice(0, 6).map((mission) => {
        const percent = mission.task_count
          ? Math.round((mission.completed_tasks / mission.task_count) * 100)
          : 0;
        return `
          <article class="mission-row" data-open-mission="${mission.id}" role="link" tabindex="0" aria-label="Open mission ${escapeHtml(mission.title)}">
            <div>
              <strong>${escapeHtml(mission.title)}</strong>
              <span>${mission.completed_tasks}/${mission.task_count} tasks · ${escapeHtml(mission.priority)} priority</span>
              <div class="mission-progress"><span style="width:${percent}%"></span></div>
            </div>
            <div>
              <span class="state-chip ${escapeHtml(mission.status)}">${escapeHtml(mission.status)}</span>
              <span class="mission-open-arrow" aria-hidden="true">→</span>
            </div>
          </article>
        `;
      }).join("");
    }

    $("#missions-full").innerHTML = missions.length
      ? missions.map((mission) => `
          <button type="button" class="table-row table-mission-card" data-open-mission="${mission.id}" aria-label="Open mission ${escapeHtml(mission.title)}">
            <strong>${escapeHtml(mission.title)}</strong>
            <span>${escapeHtml(mission.status)}</span>
            <span>${mission.completed_tasks}/${mission.task_count} tasks</span>
            <span class="mission-open-arrow" aria-hidden="true">Open →</span>
          </button>
        `).join("")
      : '<button type="button" class="table-row table-mission-card" data-open-mission-create><strong>No missions</strong><span>Idle</span><span>0 tasks</span><span class="mission-open-arrow">Create →</span></button>';
  }

  function renderAgents(snapshot) {
    const agents = snapshot.agents || [];
    $("#agent-list").innerHTML = agents.slice(0, 5).map((agent) => `
      <article class="agent-row">
        <div class="agent-avatar">${initials(agent.name)}</div>
        <div>
          <strong>${escapeHtml(agent.name)}</strong>
          <span>${escapeHtml(agent.task || "No active task")} · ${escapeHtml(agent.mission || "No mission")}</span>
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
        <p>Device: ${escapeHtml(agent.device || "Unassigned")}</p>
        <p>Task: ${escapeHtml(agent.task || "No active task")}</p>
        <p>Mission: ${escapeHtml(agent.mission || "None")}</p>
        <span class="state-chip ${escapeHtml(agent.status)}">${escapeHtml(agent.status)}</span>
        <div class="card-actions">
          <button class="mini-button" data-agent-action="toggle" data-agent-id="${agent.id}">${agent.enabled ? "Pause" : "Enable"}</button>
          <button class="mini-button" data-agent-action="edit" data-agent-id="${agent.id}">Edit</button>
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
              <strong>${escapeHtml(formatActivityEvent(event.event_type))}</strong>
              <span>${escapeHtml(event.actor)} · ${escapeHtml(event.result)}</span>
            </div>
            <time>${timeLabel(event.timestamp)}</time>
          </article>
        `).join("")
      : '<div class="activity-row"><i></i><div><strong>No recent activity</strong></div></div>';

    $("#activity-full").innerHTML = activity.length
      ? activity.map((event) => `
          <div class="table-row">
            <strong>${escapeHtml(formatActivityEvent(event.event_type))}</strong>
            <span>${escapeHtml(event.actor)}</span>
            <span>${escapeHtml(event.target || "system")}</span>
            <time>${timeLabel(event.timestamp)}</time>
          </div>
        `).join("")
      : '<div class="table-row"><strong>No activity</strong><span>—</span><span>—</span></div>';
  }

  function renderDevices(snapshot) {
    const devices = snapshot.devices || [];
    $("#devices-full").innerHTML = devices.map((device) => `
      <article class="full-card">
        <span class="count-badge">${escapeHtml(device.name.slice(0, 2).toUpperCase())}</span>
        <h3>${escapeHtml(device.name)}</h3>
        <p>${escapeHtml(device.kind)}</p>
        <p>Status: ${escapeHtml(device.status)}</p>
        <p>Live telemetry is not connected.</p>
      </article>
    `).join("");
  }

  function renderSecurity(snapshot) {
    const approvals = snapshot.approvals || [];
    $("#security-approvals").innerHTML = approvals.length
      ? approvals.map((approval) => `
          <div class="table-row">
            <strong>${escapeHtml(approval.summary)}</strong>
            <span>${escapeHtml(approval.risk)}</span>
            <span>Pending approval</span>
            <time>${timeLabel(approval.requested_at)}</time>
          </div>
        `).join("")
      : '<div class="table-row"><strong>No pending approvals</strong><span>Clear</span><span>—</span></div>';
  }

  async function loadMissionWorkspace(missionId) {
    if (!missionId) {
      setText("#workspace-mission-title", "Select a mission");
      return;
    }
    state.currentMissionId = missionId;
    try {
      const workspace = await api(`/api/v1/dashboard/missions/${missionId}`);
      renderMissionWorkspace(workspace);
    } catch (error) {
      if (/not found/i.test(error.message)) {
        renderMissionNotFound(missionId);
      } else {
        toast(error.message, true);
      }
    }

    function renderMissionNotFound(missionId) {
      setText("#workspace-mission-title", "Mission not found");
      const message = `
        <div class="mission-not-found">
          <strong>This mission does not exist or is no longer available.</strong>
          <span>Mission ID: ${escapeHtml(missionId)}</span>
          <button type="button" class="mini-button" data-back-to-missions>Back to missions</button>
        </div>
      `;
      ["workflow-graph", "task-board", "agent-collaboration", "task-details", "artifact-list", "execution-timeline", "source-trace"]
        .forEach((id) => {
          const node = document.getElementById(id);
          if (node) node.innerHTML = message;
        });
    }
  }

  function renderMissionWorkspace(workspace) {
    setText("#workspace-mission-title", workspace.mission.title);
    const mission = workspace.mission;
    const tasks = workspace.tasks || [];
    const graph = workspace.graph || { nodes: [], edges: [] };

    $("#workflow-graph").innerHTML = graph.nodes.length
      ? `
        <div class="workflow-graph-scroll">
          ${graph.nodes.map((node) => `
            <button class="graph-node" type="button" data-task-detail="${node.id}">
              <span class="state-chip ${escapeHtml(node.status)}">${escapeHtml(node.status)}</span>
              <strong>${escapeHtml(node.title)}</strong>
              <span>${escapeHtml(node.agent_id || "Unassigned")}</span>
              ${node.parent_task_id ? `<small>Depends on ${escapeHtml(node.parent_task_id.slice(0, 8))}</small>` : "<small>Root task</small>"}
            </button>
          `).join("")}
        </div>
      `
      : '<div class="empty-state">No workflow tasks have been created.</div>';

    const columns = [
      ["pending", "Ready", ["pending"]],
      ["running", "Active", ["ready", "leased", "running", "waiting_approval"]],
      ["review", "Review", []],
      ["done", "Complete", ["succeeded"]],
      ["blocked", "Blocked", ["retryable_failure", "permanent_failure", "paused", "cancelled"]],
    ];
    $("#task-board").innerHTML = columns.map(([key, label, statuses]) => {
      const columnTasks = key === "review"
        ? tasks.filter((task) => task.attempts?.some((attempt) => attempt.outcome === "failure"))
        : tasks.filter((task) => statuses.includes(task.status));
      return `
        <section class="board-column">
          <header><strong>${label}</strong><span>${columnTasks.length}</span></header>
          <div>
            ${columnTasks.length
              ? columnTasks.map((task) => `
                  <button class="board-card" type="button" data-task-detail="${task.id}">
                    <strong>${escapeHtml(task.title)}</strong>
                    <span>${escapeHtml(task.assigned_agent_id || "Unassigned")}</span>
                    <span class="state-chip ${escapeHtml(task.status)}">${escapeHtml(task.status)}</span>
                  </button>
                `).join("")
              : '<div class="board-empty">No tasks</div>'}
          </div>
        </section>
      `;
    }).join("");

    const agentMap = new Map();
    tasks.forEach((task) => {
      const agentIds = new Set([
        task.assigned_agent_id,
        ...task.attempts.map((attempt) => attempt.agent_id),
      ].filter(Boolean));
      agentIds.forEach((agentId) => {
        if (!agentMap.has(agentId)) agentMap.set(agentId, []);
        agentMap.get(agentId).push(task);
      });
    });
    $("#agent-collaboration").innerHTML = agentMap.size
      ? [...agentMap.entries()].map(([agentId, agentTasks]) => `
          <article class="collaboration-agent">
            <div class="collaboration-avatar">${escapeHtml(initials(agentId))}</div>
            <div>
              <strong>${escapeHtml(agentId)}</strong>
              <span>${agentTasks.length} task${agentTasks.length === 1 ? "" : "s"}</span>
            </div>
            <div class="collaboration-contributions">
              ${agentTasks.slice(0, 4).map((task) =>
                `<span>${escapeHtml(task.title)}</span>`
              ).join("")}
            </div>
          </article>
        `).join("")
      : '<div class="empty-state">No agent assignments or task attempts are recorded.</div>';

    $("#task-details").innerHTML = tasks.length
      ? tasks.map((task) => `
          <article class="task-detail-card" data-task-detail-card="${task.id}">
            <header>
              <div>
                <span class="panel-kicker">${escapeHtml(task.status)}</span>
                <h3>${escapeHtml(task.title)}</h3>
              </div>
              <div class="task-detail-actions">
                <button class="mini-button" type="button" data-task-edit="${task.id}">Edit</button>
                ${task.status === "paused"
                  ? `<button class="mini-button" type="button" data-task-control="resume" data-task-id="${task.id}">Resume</button>`
                  : `<button class="mini-button" type="button" data-task-control="pause" data-task-id="${task.id}">Pause</button>`}
              </div>
            </header>
            <p>${escapeHtml(task.objective)}</p>
            <dl>
              <dt>Assigned agent</dt><dd>${escapeHtml(task.assigned_agent_id || "Unassigned")}</dd>
              <dt>Risk</dt><dd>${escapeHtml(task.risk)}</dd>
              <dt>Attempts</dt><dd>${task.attempts.length}</dd>
              <dt>Artifacts</dt><dd>${task.artifacts.length}</dd>
            </dl>
            ${task.acceptance_criteria.length
              ? `<div class="acceptance-list">${task.acceptance_criteria.map((criterion) =>
                  `<span>${escapeHtml(criterion)}</span>`
                ).join("")}</div>`
              : ""}
          </article>
        `).join("")
      : '<div class="empty-state">No task details are available.</div>';

    $("#artifact-list").innerHTML = workspace.artifacts.length
      ? workspace.artifacts.map((artifact) => `
          <article class="artifact-row">
            <div>
              <strong>${escapeHtml(artifact.path)}</strong>
              <span>${escapeHtml(artifact.media_type || "unknown type")} · ${artifact.size_bytes ?? "unknown"} bytes</span>
            </div>
            <span class="artifact-sha">${escapeHtml(artifact.sha256 ? artifact.sha256.slice(0, 12) : "No hash")}</span>
          </article>
        `).join("")
      : '<div class="empty-state">No artifacts have been recorded.</div>';

    $("#execution-timeline").innerHTML = workspace.timeline.length
      ? workspace.timeline.map((item) => `
          <article class="timeline-row">
            <time>${timeLabel(item.timestamp)}</time>
            <i></i>
            <div>
              <strong>${escapeHtml(item.title)}</strong>
              <span>${escapeHtml(item.actor || "system")} · ${escapeHtml(item.detail || "")}</span>
              ${item.metadata ? `<small>${escapeHtml(JSON.stringify(item.metadata))}</small>` : ""}
            </div>
          </article>
        `).join("")
      : '<div class="empty-state">No execution events are recorded.</div>';

    const trace = workspace.trace || {};
    const source = trace.source || {};
    const planner = trace.planner || {};
    const started = trace.started || {};
    $("#source-trace").innerHTML = `
      <article class="trace-card">
        <span class="panel-kicker">1 · STT / input</span>
        <h3>Original speech or prompt</h3>
        <dl>
          <dt>Source</dt><dd>${escapeHtml(source.source || "text")}</dd>
          <dt>Language</dt><dd>${escapeHtml(source.language || "not recorded")}</dd>
          <dt>Transcript</dt><dd>${escapeHtml(source.transcript || workspace.mission.original_prompt)}</dd>
        </dl>
      </article>
      <article class="trace-card">
        <span class="panel-kicker">2 · Planner</span>
        <h3>Subtask decomposition</h3>
        <dl>
          <dt>Tasks planned</dt><dd>${escapeHtml(planner.task_count ?? tasks.length)}</dd>
          <dt>Plan source</dt><dd>${escapeHtml(planner.plan ? "Structured planner" : "Default fallback")}</dd>
          <dt>Assignments</dt><dd>${escapeHtml(tasks.map((task) =>
            `${task.title} → ${task.assigned_agent_id || "unassigned"}`
          ).join(" | ") || "No subtasks")}</dd>
        </dl>
      </article>
      <article class="trace-card">
        <span class="panel-kicker">3 · Execution</span>
        <h3>Agents and attempts</h3>
        <dl>
          <dt>Started tasks</dt><dd>${escapeHtml(started.started_tasks ?? "Not recorded")}</dd>
          <dt>Worked on</dt><dd>${escapeHtml(tasks.map((task) =>
            task.attempts.map((attempt) => attempt.agent_id).join(", ")
          ).filter(Boolean).join(" | ") || "No execution attempts recorded")}</dd>
          <dt>Status</dt><dd>${escapeHtml(workspace.mission.status)}</dd>
        </dl>
      </article>
    `;
  }

  async function refresh() {
    const wasFirstLoad = !state.loaded;
    try {
      const snapshot = await api("/api/v1/dashboard/overview");
      render(snapshot);
      state.loaded = true;
      const connectionLabel = $("#connection-label");
      connectionLabel.textContent = "Live";
      connectionLabel.className = "";
      if (wasFirstLoad) {
        const loading = $("#app-loading");
        if (loading) loading.hidden = true;
        toast("NOVA dashboard connected");
      }
    } catch (error) {
      const connectionLabel = $("#connection-label");
      connectionLabel.textContent = "Disconnected";
      connectionLabel.className = "error";
      if (wasFirstLoad) {
        const loading = $("#app-loading");
        if (loading) loading.hidden = true;
        toast("Could not reach NOVA backend", true);
      }
    }
  }

  function connectSocket() {
    const protocol = location.protocol === "https:" ? "wss:" : "ws:";
    state.socket = new WebSocket(`${protocol}//${location.host}/ws/v1/dashboard`);
    state.socket.onopen = () => {
      state.reconnecting = false;
      const connectionLabel = $("#connection-label");
      connectionLabel.textContent = "Live";
      connectionLabel.className = "";
      const indicator = $("#ws-reconnect-indicator");
      if (indicator) indicator.hidden = true;
      if (!novaVoice.active && novaVoice.state === "offline") {
        novaVoice.setState("idle");
      }
    };
    state.socket.onmessage = (event) => render(JSON.parse(event.data));
    state.socket.onclose = () => {
      state.reconnecting = true;
      const connectionLabel = $("#connection-label");
      connectionLabel.textContent = "Reconnecting";
      connectionLabel.className = "warning";
      const indicator = $("#ws-reconnect-indicator");
      if (indicator) indicator.hidden = false;
      novaVoice.setState("offline");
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
    if (name === "mission-workspace") {
      const select = $("#workspace-mission-select");
      loadMissionWorkspace(state.currentMissionId || select?.value || "");
    }
  }

  async function submitChat(message) {
    if (!message.trim()) return;
    const language = $("#chat-language").value;
    const chat = $("#chat-messages");
    chat.insertAdjacentHTML("beforeend", `<div class="chat-message user"><span>You</span><p>${escapeHtml(message)}</p></div>`);
    $("#chat-input").value = "";
    const core = $("#nova-core");
    if (core) {
      core.dataset.state = "listening";
      core.setAttribute("aria-label", "NOVA Core state: listening");
      setText("#nova-core-state", "Listening");
    }
    try {
      const result = await api("/api/v1/dashboard/chat", {
        method: "POST",
        body: JSON.stringify({ message, language }),
      });
      chat.insertAdjacentHTML("beforeend", `<div class="chat-message nova"><span>NOVA · ${escapeHtml(result.model)}</span><p>${escapeHtml(result.response)}</p></div>`);
      chat.scrollTop = chat.scrollHeight;
      await refresh();
    } catch (error) {
      toast(error.message, true);
    }
  }

  $$(".nav-item").forEach((item) => item.addEventListener("click", () => openView(item.dataset.view)));
  $$("[data-open-view]").forEach((button) => button.addEventListener("click", () => openView(button.dataset.openView)));
  $("#new-mission-button").addEventListener("click", () => {
    $("#mission-create-panel").hidden = false;
    $("#mission-create-title").focus();
  });
  $("#cancel-mission-create").addEventListener("click", () => {
    $("#mission-create-panel").hidden = true;
  });
  $("#new-agent-button").addEventListener("click", () => {
    $("#agent-create-panel").hidden = false;
    $("#agent-create-name").focus();
  });
  $("#cancel-agent-create").addEventListener("click", () => {
    $("#agent-create-panel").hidden = true;
  });
  $("#agent-create-panel").addEventListener("submit", async (event) => {
    event.preventDefault();
    const name = $("#agent-create-name").value.trim();
    const role = $("#agent-create-role").value;
    const concurrency = Number.parseInt($("#agent-create-concurrency").value, 10) || 1;
    if (!name) return;
    try {
      await api("/api/v1/agents", {
        method: "POST",
        body: JSON.stringify({
          name,
          role,
          concurrency_limit: concurrency,
        }),
      });
      $("#agent-create-panel").hidden = true;
      $("#agent-create-name").value = "";
      await refresh();
      toast("Subagent created");
    } catch (error) {
      toast(error.message, true);
    }
  });
  $("#mission-create-panel").addEventListener("submit", async (event) => {
    event.preventDefault();
    const title = $("#mission-create-title").value.trim();
    const objective = $("#mission-create-objective").value.trim();
    if (!title || !objective) return;
    try {
      const mission = await api("/api/v1/missions", {
        method: "POST",
        body: JSON.stringify({
          title,
          objective,
          requester_id: "00000000-0000-0000-0000-000000000001",
          priority: $("#mission-create-priority").value,
          risk_class: "medium",
          auto_plan: true,
        }),
      });
      $("#mission-create-panel").hidden = true;
      $("#mission-create-title").value = "";
      $("#mission-create-objective").value = "";
      await refresh();
      state.currentMissionId = mission.id;
      history.pushState({ missionId: mission.id }, "", `/missions/${mission.id}`);
      openView("mission-workspace");
      toast("Mission created");
    } catch (error) {
      toast(error.message, true);
    }
  });
  $("#workspace-mission-select").addEventListener("change", (event) => {
    loadMissionWorkspace(event.target.value);
  });
  $$(".workspace-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      $$(".workspace-tab").forEach((item) => item.classList.toggle("active", item === tab));
      $$(".mission-tab").forEach((panel) =>
        panel.classList.toggle("active", panel.dataset.missionPanel === tab.dataset.missionTab)
      );
    });
  });

  $("#menu-button").addEventListener("click", () => $("#sidebar").classList.toggle("open"));
  $("#nova-core").addEventListener("click", () => {
    if (novaVoice.active) novaVoice.interrupt();
    else novaVoice.start();
  });
  $("#voice-toggle").addEventListener("click", () => {
    if (novaVoice.active) novaVoice.interrupt();
    else novaVoice.start();
  });
  $("#voice-mute").addEventListener("click", () => novaVoice.toggleMute());
  $("#voice-close").addEventListener("click", () => novaVoice.end());
  $("#switch-to-text").addEventListener("click", () => {
    novaVoice.end();
    openView("chat");
  });
  $("#voice-continuous").addEventListener("change", (event) => {
    novaVoice.continuous = event.target.checked;
  });
  $("#voice-button").addEventListener("click", () => {
    const voiceButton = $("#voice-button");
    const active = voiceButton.getAttribute("aria-pressed") !== "true";
    voiceButton.setAttribute("aria-pressed", String(active));
    if (active) novaVoice.start();
    else novaVoice.end();
  });
  $("#command-collapse").addEventListener("click", () => {
    const bar = $(".command-bar");
    const collapsed = bar.classList.toggle("collapsed");
    $("#command-collapse").setAttribute("aria-expanded", String(!collapsed));
    $("#command-collapse").setAttribute("aria-label", collapsed ? "Expand command bar" : "Collapse command bar");
  });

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
    const agentAction = event.target.closest("[data-agent-action]");
    if (agentAction) {
      const agentId = agentAction.dataset.agentId;
      const action = agentAction.dataset.agentAction;
      if (action === "toggle") {
        const agent = (state.snapshot?.agents || []).find((item) => item.id === agentId);
        if (!agent) return;
        try {
          await api(`/api/v1/agents/${agentId}`, {
            method: "PATCH",
            body: JSON.stringify({ enabled: !agent.enabled }),
          });
          toast(agent.enabled ? "Subagent paused" : "Subagent enabled");
          await refresh();
        } catch (error) {
          toast(error.message, true);
        }
      }
      if (action === "edit") {
        const agent = (state.snapshot?.agents || []).find((item) => item.id === agentId);
        if (!agent) return;
        const name = window.prompt("Subagent name", agent.name);
        if (name === null) return;
        const role = window.prompt("Subagent role", agent.role);
        if (role === null) return;
        try {
          await api(`/api/v1/agents/${agentId}`, {
            method: "PATCH",
            body: JSON.stringify({ name: name.trim(), role: role.trim() }),
          });
          toast("Subagent updated");
          await refresh();
        } catch (error) {
          toast(error.message, true);
        }
      }
      return;
    }

    const backToMissions = event.target.closest("[data-back-to-missions]");
    if (backToMissions) {
      history.pushState({}, "", "/dashboard");
      openView("missions");
      return;
    }
    const openMissionCreate = event.target.closest("[data-open-mission-create]");
    if (openMissionCreate) {
      openView("missions");
      const panel = $("#mission-create-panel");
      panel.hidden = false;
      $("#mission-create-title").focus();
      return;
    }

    const openMission = event.target.closest("[data-open-mission]");
    if (openMission) {
      state.currentMissionId = openMission.dataset.openMission;
      history.pushState(
        { missionId: state.currentMissionId },
        "",
        `/missions/${state.currentMissionId}`
      );
      openView("mission-workspace");
      return;
    }

    const taskDetail = event.target.closest("[data-task-detail]");
    if (taskDetail) {
      $$(".workspace-tab").forEach((tab) =>
        tab.classList.toggle("active", tab.dataset.missionTab === "details")
      );
      $$(".mission-tab").forEach((panel) =>
        panel.classList.toggle("active", panel.dataset.missionPanel === "details")
      );
      const detail = $(`[data-task-detail-card="${taskDetail.dataset.taskDetail}"]`);
      detail?.scrollIntoView({ behavior: "smooth", block: "start" });
      openView("mission-workspace");
      return;
    }

    const taskEdit = event.target.closest("[data-task-edit]");
    if (taskEdit) {
      const taskId = taskEdit.dataset.taskEdit;
      const card = $(`[data-task-detail-card="${taskId}"]`);
      const title = card?.querySelector("h3")?.textContent || "";
      const objective = card?.querySelector("p")?.textContent || "";
      const newTitle = window.prompt("Task title", title);
      if (newTitle === null) return;
      const newObjective = window.prompt("Task instructions", objective);
      if (newObjective === null) return;
      const assignedAgent = window.prompt(
        "Assigned agent ID (leave empty to keep it)",
        ""
      );
      try {
        await api(`/api/v1/tasks/${taskId}`, {
          method: "PATCH",
          body: JSON.stringify({
            title: newTitle,
            objective: newObjective,
            assigned_agent_id: assignedAgent?.trim() || null,
          }),
        });
        toast("Task instructions updated");
        await loadMissionWorkspace(state.currentMissionId);
      } catch (error) {
        toast(error.message, true);
      }
      return;
    }

    const taskControl = event.target.closest("[data-task-control]");
    if (taskControl) {
      const taskId = taskControl.dataset.taskId;
      const action = taskControl.dataset.taskControl;
      try {
        await api(`/api/v1/tasks/${taskId}/${action}`, { method: "POST" });
        toast(`Task ${action}d`);
        await loadMissionWorkspace(state.currentMissionId);
      } catch (error) {
        toast(error.message, true);
      }
      return;
    }

    const brainNode = event.target.closest("[data-brain-agent]");
    if (brainNode) {
      $("#brain-nodes").dataset.selected = brainNode.dataset.brainAgent;
      $$(".brain-node").forEach((node) =>
        node.classList.toggle("selected", node.dataset.brainAgent === brainNode.dataset.brainAgent)
      );
      openView("agents");
      return;
    }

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

  document.addEventListener("keydown", (event) => {
    if (!["Enter", " "].includes(event.key)) return;
    const missionCard = event.target.closest?.("[data-open-mission]");
    if (missionCard) {
      event.preventDefault();
      missionCard.click();
    }
    const createCard = event.target.closest?.("[data-open-mission-create]");
    if (createCard) {
      event.preventDefault();
      createCard.click();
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

  function handleRouteNavigation() {
    const match = window.location.pathname.match(/^\/missions\/([^/]+)$/);
    if (match) {
      state.currentMissionId = match[1];
      openView("mission-workspace");
    }
  }
  window.addEventListener("popstate", handleRouteNavigation);

  /* ── Keyboard shortcuts ─────────────────────────────────────────── */
  window.addEventListener("keydown", (event) => {
    if (event.ctrlKey || event.metaKey) {
      if (event.key === "k") {
        event.preventDefault();
        const search = $("#global-search");
        if (search) {
          search.focus();
          const view = $("#overview");
          if (view && !view.classList.contains("active")) openView("overview");
        }
      }
      if (event.key === "/" && !event.shiftKey) {
        event.preventDefault();
        toast("Ctrl+K search · Ctrl+R refresh · Esc close panels");
      }
    }
    if (event.key === "Escape") {
      const panel = $("#mission-create-panel");
      if (panel && !panel.hidden) {
        $("#cancel-mission-create").click();
        return;
      }
      const agentPanel = $("#agent-create-panel");
      if (agentPanel && !agentPanel.hidden) {
        $("#cancel-agent-create").click();
        return;
      }
      const sidebar = $("#sidebar");
      if (sidebar.classList.contains("open")) sidebar.classList.remove("open");
    }
    if (event.key === "r" && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      refresh();
    }
  });

  refresh();
  handleRouteNavigation();
  connectSocket();
})();

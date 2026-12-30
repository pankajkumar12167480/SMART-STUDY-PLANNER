/**
 * Server-persisted Pomodoro & Study Timer controller.
 * Survives page refreshes and prevents duplicate active sessions via Django APIs.
 */
document.addEventListener("DOMContentLoaded", () => {
  const root = document.getElementById("pomodoroRoot");
  if (!root) return;

  const focusMins = Number(root.dataset.focusMinutes || 25);
  const shortBreakMins = Number(root.dataset.shortBreakMinutes || 5);
  const longBreakMins = Number(root.dataset.longBreakMinutes || 15);
  const cyclesBeforeLong = Number(root.dataset.cyclesBeforeLong || 4);
  const csrfToken = root.dataset.csrfToken;

  const urls = {
    start: root.dataset.startUrl,
    pause: root.dataset.pauseUrl,
    resume: root.dataset.resumeUrl,
    stop: root.dataset.stopUrl,
    discard: root.dataset.discardUrl,
  };

  const displayEl = document.getElementById("timerDisplay");
  const modeLabelEl = document.getElementById("timerModeLabel");
  const stateBadgeEl = document.getElementById("timerStateBadge");
  const cycleLabelEl = document.getElementById("timerCycleCount");
  const statusEl = document.getElementById("timerStatusBanner");
  const subjectNameInput = document.getElementById("timerSubjectNameInput");
  const taskSelect = document.getElementById("timerTaskSelect");
  const notesInput = document.getElementById("timerSessionNotes");

  const startBtn = document.getElementById("timerStartBtn");
  const pauseBtn = document.getElementById("timerPauseBtn");
  const resumeBtn = document.getElementById("timerResumeBtn");
  const stopBtn = document.getElementById("timerStopBtn");
  const discardBtn = document.getElementById("timerDiscardBtn");
  const modeButtons = document.querySelectorAll("[data-timer-mode]");

  const dailyHoursEl = document.getElementById("timerDailyHours");
  const weeklyHoursEl = document.getElementById("timerWeeklyHours");
  const sessionsListEl = document.getElementById("todaysSessionsList");

  const initialNode = document.getElementById("activeTimerData");
  let activeTimer = initialNode ? JSON.parse(initialNode.textContent) : null;

  let selectedMode = activeTimer ? activeTimer.timer_mode : "focus";
  let completedCycles = activeTimer ? activeTimer.pomodoro_cycles_completed : 0;
  let remainingSeconds = activeTimer ? activeTimer.remaining_seconds : focusMins * 60;
  let tickerId = null;

  function modeDefaultSeconds(mode) {
    if (mode === "short_break") return shortBreakMins * 60;
    if (mode === "long_break") return longBreakMins * 60;
    return focusMins * 60;
  }

  function modeTitle(mode) {
    if (mode === "short_break") return "Short Break";
    if (mode === "long_break") return "Long Break";
    return "Focus Session";
  }

  function formatMMSS(secs) {
    const safe = Math.max(0, Number(secs || 0));
    const mins = Math.floor(safe / 60);
    const rem = safe % 60;
    return `${String(mins).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
  }

  function showStatus(msg, tone = "info") {
    if (!statusEl) return;
    statusEl.className = `alert alert-${tone} small border-0 py-2 px-3 mt-3 mb-0`;
    statusEl.textContent = msg;
    statusEl.classList.remove("d-none");
  }

  async function apiPost(url, body = {}) {
    const res = await fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken,
      },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    return { ok: res.ok, status: res.status, data };
  }

  function stopLocalTicker() {
    if (tickerId) {
      clearInterval(tickerId);
      tickerId = null;
    }
  }

  function startLocalTicker() {
    stopLocalTicker();
    tickerId = setInterval(() => {
      if (!activeTimer || activeTimer.status !== "running") return;
      remainingSeconds = Math.max(0, remainingSeconds - 1);
      renderUI();
      if (remainingSeconds <= 0) {
        stopLocalTicker();
        handleAutoComplete();
      }
    }, 1000);
  }

  function updateTotals(totals) {
    if (!totals) return;
    if (dailyHoursEl) dailyHoursEl.textContent = `${totals.daily_hours}h (${totals.daily_minutes}m)`;
    if (weeklyHoursEl) weeklyHoursEl.textContent = `${totals.weekly_hours}h (${totals.weekly_minutes}m)`;
  }

  function prependSavedSession(saved) {
    if (!saved || !sessionsListEl) return;
    const emptyEl = document.getElementById("todaysSessionsEmpty");
    if (emptyEl) emptyEl.remove();

    const row = document.createElement("div");
    row.className = "d-flex justify-content-between align-items-center py-2 border-bottom border-light";

    const left = document.createElement("div");
    const subj = document.createElement("div");
    subj.className = "small fw-semibold";
    subj.textContent = saved.subject_name;
    const meta = document.createElement("div");
    meta.className = "text-muted";
    meta.style.fontSize = "0.75rem";
    meta.textContent = `${saved.started_at} · ${saved.mode_display}`;
    left.append(subj, meta);

    const badge = document.createElement("span");
    badge.className = "badge badge-soft-primary";
    badge.textContent = `${saved.duration_minutes}m`;

    row.append(left, badge);
    sessionsListEl.prepend(row);
  }

  function renderUI() {
    displayEl.textContent = formatMMSS(remainingSeconds);
    modeLabelEl.textContent = modeTitle(selectedMode);
    cycleLabelEl.textContent = String(completedCycles);

    const isRunning = activeTimer && activeTimer.status === "running";
    const isPaused = activeTimer && activeTimer.status === "paused";
    const hasActive = Boolean(activeTimer);

    if (isRunning) {
      stateBadgeEl.className = "badge badge-soft-success mb-2";
      stateBadgeEl.textContent = "Running (Persisted)";
      document.title = `${formatMMSS(remainingSeconds)} · ${modeTitle(selectedMode)} — StudyFlow`;
    } else if (isPaused) {
      stateBadgeEl.className = "badge badge-soft-warning mb-2";
      stateBadgeEl.textContent = "Paused (Saved)";
      document.title = `Paused ${formatMMSS(remainingSeconds)} — StudyFlow`;
    } else {
      stateBadgeEl.className = "badge badge-soft-neutral mb-2";
      stateBadgeEl.textContent = "Ready";
      document.title = "Study Timer — StudyFlow";
    }

    startBtn.classList.toggle("d-none", hasActive);
    pauseBtn.classList.toggle("d-none", !isRunning);
    resumeBtn.classList.toggle("d-none", !isPaused);
    stopBtn.classList.toggle("d-none", !hasActive);
    discardBtn.classList.toggle("d-none", !hasActive);

    if (subjectNameInput) subjectNameInput.disabled = hasActive;
    if (taskSelect) taskSelect.disabled = hasActive;

    modeButtons.forEach((btn) => {
      const btnMode = btn.dataset.timerMode;
      btn.classList.toggle("btn-brand", btnMode === selectedMode);
      btn.classList.toggle("btn-ghost", btnMode !== selectedMode);
      btn.disabled = hasActive;
    });

    if (activeTimer) {
      if (subjectNameInput && activeTimer.subject_name) subjectNameInput.value = activeTimer.subject_name;
      if (taskSelect && activeTimer.task_id) taskSelect.value = String(activeTimer.task_id);
      if (notesInput && activeTimer.notes && !notesInput.value) notesInput.value = activeTimer.notes;
    }
  }

  function syncFromServerTimer(serverTimer) {
    activeTimer = serverTimer;
    if (activeTimer) {
      selectedMode = activeTimer.timer_mode;
      remainingSeconds = activeTimer.remaining_seconds;
      completedCycles = activeTimer.pomodoro_cycles_completed || completedCycles;
      renderUI();
      if (activeTimer.status === "running") {
        if (remainingSeconds <= 0) {
          handleAutoComplete();
        } else {
          startLocalTicker();
        }
      } else {
        stopLocalTicker();
      }
    } else {
      stopLocalTicker();
      remainingSeconds = modeDefaultSeconds(selectedMode);
      renderUI();
    }
  }

  async function handleAutoComplete() {
    const result = await apiPost(urls.stop, {
      save: true,
      notes: notesInput ? notesInput.value : "",
    });
    if (!result.ok) {
      showStatus(result.data.error || "Could not finalize timer session.", "danger");
      return;
    }
    updateTotals(result.data.totals);
    prependSavedSession(result.data.saved_session);
    completedCycles = result.data.pomodoro_cycles_completed || completedCycles;
    activeTimer = null;

    if (result.data.completed_mode === "focus") {
      const badgeNote = result.data.new_badges && result.data.new_badges.length
        ? ` Unlocked: ${result.data.new_badges.join(", ")}!`
        : "";
      showStatus(
        `Focus session saved (${result.data.duration_minutes}m). Streak: ${result.data.current_streak} day(s).${badgeNote}`,
        "success"
      );
      selectedMode = completedCycles % cyclesBeforeLong === 0 ? "long_break" : "short_break";
    } else {
      showStatus("Break completed! Ready for your next focus block.", "info");
      selectedMode = "focus";
    }
    remainingSeconds = modeDefaultSeconds(selectedMode);
    renderUI();
  }

  startBtn.addEventListener("click", async () => {
    const subjectName = subjectNameInput ? subjectNameInput.value.trim() : "";
    if (selectedMode === "focus" && !subjectName) {
      showStatus("Please enter a subject name before starting a focus session.", "warning");
      if (subjectNameInput) subjectNameInput.focus();
      return;
    }
    const res = await apiPost(urls.start, {
      timer_mode: selectedMode,
      subject_name: subjectName || null,
      task_id: taskSelect && taskSelect.value ? taskSelect.value : null,
      notes: notesInput ? notesInput.value : "",
      pomodoro_cycles_completed: completedCycles,
    });
    if (res.status === 409 && res.data.active_timer) {
      showStatus(res.data.error, "warning");
      syncFromServerTimer(res.data.active_timer);
      return;
    }
    if (!res.ok) {
      showStatus(res.data.error || "Unable to start study session.", "danger");
      return;
    }
    updateTotals(res.data.totals);
    showStatus(`${modeTitle(selectedMode)} started and persisted.`, "info");
    syncFromServerTimer(res.data.active_timer);
  });

  pauseBtn.addEventListener("click", async () => {
    const res = await apiPost(urls.pause);
    if (!res.ok) {
      showStatus(res.data.error || "Unable to pause session.", "danger");
      return;
    }
    showStatus("Session paused. Your progress is safely saved.", "warning");
    syncFromServerTimer(res.data.active_timer);
  });

  resumeBtn.addEventListener("click", async () => {
    const res = await apiPost(urls.resume);
    if (!res.ok) {
      showStatus(res.data.error || "Unable to resume session.", "danger");
      return;
    }
    showStatus("Session resumed.", "info");
    syncFromServerTimer(res.data.active_timer);
  });

  stopBtn.addEventListener("click", async () => {
    stopLocalTicker();
    const res = await apiPost(urls.stop, {
      save: true,
      notes: notesInput ? notesInput.value : "",
    });
    if (!res.ok) {
      showStatus(res.data.error || "Unable to stop session.", "danger");
      return;
    }
    updateTotals(res.data.totals);
    prependSavedSession(res.data.saved_session);
    completedCycles = res.data.pomodoro_cycles_completed || completedCycles;
    activeTimer = null;
    if (res.data.saved_session_id) {
      showStatus(
        `Session stopped and saved (${res.data.duration_minutes}m logged). Streak: ${res.data.current_streak} day(s).`,
        "success"
      );
    } else {
      showStatus("Break session ended.", "info");
    }
    remainingSeconds = modeDefaultSeconds(selectedMode);
    renderUI();
  });

  discardBtn.addEventListener("click", async () => {
    stopLocalTicker();
    const res = await apiPost(urls.discard);
    if (!res.ok) {
      showStatus(res.data.error || "Unable to discard session.", "danger");
      return;
    }
    activeTimer = null;
    remainingSeconds = modeDefaultSeconds(selectedMode);
    showStatus("Active timer discarded without logging.", "secondary");
    renderUI();
  });

  modeButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      if (activeTimer) return;
      selectedMode = btn.dataset.timerMode;
      remainingSeconds = modeDefaultSeconds(selectedMode);
      renderUI();
    });
  });

  syncFromServerTimer(activeTimer);
});

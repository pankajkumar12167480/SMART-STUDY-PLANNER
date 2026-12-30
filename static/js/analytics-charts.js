/**
 * Performance Analytics Chart.js loaders (Theme-Aware).
 */
const analyticsChartInstances = [];

document.addEventListener("DOMContentLoaded", () => {
  const root = document.getElementById("analyticsRoot");
  if (!root || typeof Chart === "undefined") return;

  loadDailyHoursChart(root.dataset.hoursUrl);
  loadWeeklyHoursChart(root.dataset.weeklyUrl);
  loadMonthlyHoursChart(root.dataset.monthlyUrl);
  loadSubjectDistributionChart(root.dataset.distributionUrl);
  loadTaskCompletionChart(root.dataset.tasksUrl);
  loadExamTrendsChart(root.dataset.trendsUrl);
  loadStudyVsMarksChart(root.dataset.correlationUrl);

  window.addEventListener("studyflow:themechange", applyThemeToAnalyticsCharts);
});

function getAnalyticsColors() {
  const isDark = document.documentElement.getAttribute("data-theme") === "dark";
  return {
    tick: isDark ? "#94a3b8" : "#64748b",
    grid: isDark ? "rgba(148, 163, 184, 0.12)" : "#f1f5f9",
    legend: isDark ? "#cbd5e1" : "#475569",
    planned: isDark ? "#334155" : "#e2e8f0",
    surfaceBorder: isDark ? "#111827" : "#ffffff",
  };
}

function registerChart(instance) {
  if (instance) analyticsChartInstances.push(instance);
  return instance;
}

function applyThemeToAnalyticsCharts() {
  const c = getAnalyticsColors();
  analyticsChartInstances.forEach((chart) => {
    if (chart.options.plugins?.legend?.labels) {
      chart.options.plugins.legend.labels.color = c.legend;
    }
    if (chart.options.scales) {
      Object.values(chart.options.scales).forEach((scale) => {
        if (scale.ticks) scale.ticks.color = c.tick;
        if (scale.grid && scale.grid.drawOnChartArea !== false) {
          scale.grid.color = c.grid;
        }
      });
    }
    chart.update();
  });
}

async function fetchJSON(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

function toggleEmptyNotice(emptyId, canvasId, hasData) {
  const emptyEl = document.getElementById(emptyId);
  const canvasEl = document.getElementById(canvasId);
  if (emptyEl) emptyEl.classList.toggle("d-none", hasData);
  if (canvasEl) canvasEl.classList.toggle("d-none", !hasData);
}

async function loadDailyHoursChart(url) {
  const canvas = document.getElementById("analyticsHoursChart");
  if (!canvas || !url) return;

  let chart = null;
  const render = async (days) => {
    try {
      const data = await fetchJSON(`${url}?days=${encodeURIComponent(days)}`);
      const hasData = data.completed.some((v) => v > 0) || data.planned.some((v) => v > 0);
      toggleEmptyNotice("hoursEmpty", "analyticsHoursChart", hasData);
      if (!hasData) return;

      const c = getAnalyticsColors();
      if (chart) chart.destroy();
      chart = registerChart(
        new Chart(canvas.getContext("2d"), {
          type: "bar",
          data: {
            labels: data.labels,
            datasets: [
              { label: "Logged Hours", data: data.completed, backgroundColor: "#6366f1", borderRadius: 5 },
              { label: "Planned Hours", data: data.planned, backgroundColor: c.planned, borderRadius: 5 },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { labels: { color: c.legend } } },
            scales: {
              x: { ticks: { color: c.tick }, grid: { display: false } },
              y: { beginAtZero: true, ticks: { color: c.tick }, grid: { color: c.grid } },
            },
          },
        })
      );
    } catch (err) {
      console.error("Failed loading daily hours chart", err);
    }
  };

  await render(14);
  const rangeSelect = document.getElementById("analyticsDailyRange");
  if (rangeSelect) {
    rangeSelect.addEventListener("change", (e) => render(e.target.value));
  }
}

async function loadWeeklyHoursChart(url) {
  const canvas = document.getElementById("weeklyTrendChart");
  if (!canvas || !url) return;
  try {
    const data = await fetchJSON(url);
    const hasData = data.hours.some((v) => v > 0) || data.tasks_completed.some((v) => v > 0);
    toggleEmptyNotice("weeklyEmpty", "weeklyTrendChart", hasData);
    if (!hasData) return;

    const c = getAnalyticsColors();
    registerChart(
      new Chart(canvas.getContext("2d"), {
        type: "line",
        data: {
          labels: data.labels,
          datasets: [
            {
              label: "Weekly Study Hours",
              data: data.hours,
              borderColor: "#6366f1",
              backgroundColor: "rgba(99, 102, 241, 0.14)",
              fill: true,
              tension: 0.3,
              yAxisID: "yHours",
            },
            {
              label: "Tasks Completed",
              data: data.tasks_completed,
              borderColor: "#10b981",
              backgroundColor: "#10b981",
              tension: 0.3,
              yAxisID: "yTasks",
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { labels: { color: c.legend } } },
          scales: {
            x: { ticks: { color: c.tick }, grid: { display: false } },
            yHours: { type: "linear", position: "left", beginAtZero: true, ticks: { color: c.tick }, grid: { color: c.grid } },
            yTasks: { type: "linear", position: "right", beginAtZero: true, ticks: { color: c.tick }, grid: { drawOnChartArea: false } },
          },
        },
      })
    );
  } catch (err) {
    console.error("Failed loading weekly productivity chart", err);
  }
}

async function loadMonthlyHoursChart(url) {
  const canvas = document.getElementById("monthlyHoursChart");
  if (!canvas || !url) return;
  try {
    const data = await fetchJSON(url);
    const hasData = data.hours.some((v) => v > 0);
    toggleEmptyNotice("monthlyEmpty", "monthlyHoursChart", hasData);
    if (!hasData) return;

    const c = getAnalyticsColors();
    registerChart(
      new Chart(canvas.getContext("2d"), {
        type: "bar",
        data: {
          labels: data.labels,
          datasets: [
            {
              label: "Monthly Hours",
              data: data.hours,
              backgroundColor: "#3b82f6",
              borderRadius: 6,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { labels: { color: c.legend } } },
          scales: {
            x: { ticks: { color: c.tick }, grid: { display: false } },
            y: { beginAtZero: true, ticks: { color: c.tick }, grid: { color: c.grid } },
          },
        },
      })
    );
  } catch (err) {
    console.error("Failed loading monthly hours chart", err);
  }
}

async function loadSubjectDistributionChart(url) {
  const canvas = document.getElementById("subjectDistributionChart");
  if (!canvas || !url) return;
  try {
    const data = await fetchJSON(url);
    const hasData = data.hours && data.hours.length > 0;
    toggleEmptyNotice("distributionEmpty", "subjectDistributionChart", hasData);
    if (!hasData) return;

    const c = getAnalyticsColors();
    registerChart(
      new Chart(canvas.getContext("2d"), {
        type: "doughnut",
        data: {
          labels: data.labels,
          datasets: [
            {
              data: data.hours,
              backgroundColor: data.colors,
              borderWidth: 2,
              borderColor: c.surfaceBorder,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { position: "bottom", labels: { color: c.legend } } },
        },
      })
    );
  } catch (err) {
    console.error("Failed loading distribution chart", err);
  }
}

async function loadTaskCompletionChart(url) {
  const canvas = document.getElementById("taskCompletionChart");
  if (!canvas || !url) return;
  try {
    const data = await fetchJSON(url);
    const hasData = data.total > 0;
    toggleEmptyNotice("tasksEmpty", "taskCompletionChart", hasData);
    if (!hasData) return;

    const c = getAnalyticsColors();
    registerChart(
      new Chart(canvas.getContext("2d"), {
        type: "doughnut",
        data: {
          labels: data.labels,
          datasets: [
            {
              data: data.counts,
              backgroundColor: data.colors,
              borderWidth: 2,
              borderColor: c.surfaceBorder,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { position: "bottom", labels: { color: c.legend } } },
        },
      })
    );
  } catch (err) {
    console.error("Failed loading task completion chart", err);
  }
}

async function loadExamTrendsChart(url) {
  const canvas = document.getElementById("examTrendsChart");
  if (!canvas || !url) return;
  try {
    const data = await fetchJSON(url);
    const hasData = data.scores && data.scores.length > 0;
    toggleEmptyNotice("trendsEmpty", "examTrendsChart", hasData);
    if (!hasData) return;

    const c = getAnalyticsColors();
    registerChart(
      new Chart(canvas.getContext("2d"), {
        type: "line",
        data: {
          labels: data.labels,
          datasets: [
            {
              label: "Score (%)",
              data: data.scores,
              borderColor: "#10b981",
              backgroundColor: "rgba(16, 185, 129, 0.14)",
              fill: true,
              tension: 0.3,
              pointRadius: 4,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { labels: { color: c.legend } } },
          scales: {
            x: { ticks: { color: c.tick }, grid: { display: false } },
            y: { beginAtZero: true, max: 100, ticks: { color: c.tick }, grid: { color: c.grid } },
          },
        },
      })
    );
  } catch (err) {
    console.error("Failed loading exam trends chart", err);
  }
}

async function loadStudyVsMarksChart(url) {
  const canvas = document.getElementById("studyVsMarksChart");
  if (!canvas || !url) return;
  try {
    const data = await fetchJSON(url);
    const hasData = data.labels && data.labels.length > 0;
    toggleEmptyNotice("correlationEmpty", "studyVsMarksChart", hasData);
    if (!hasData) return;

    const c = getAnalyticsColors();
    registerChart(
      new Chart(canvas.getContext("2d"), {
        type: "bar",
        data: {
          labels: data.labels,
          datasets: [
            {
              label: "Study Hours",
              data: data.study_hours,
              backgroundColor: "#3b82f6",
              yAxisID: "yHours",
              borderRadius: 5,
            },
            {
              label: "Avg Exam Score (%)",
              data: data.avg_marks,
              backgroundColor: "#6366f1",
              yAxisID: "yMarks",
              borderRadius: 5,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { labels: { color: c.legend } } },
          scales: {
            x: { ticks: { color: c.tick }, grid: { display: false } },
            yHours: { type: "linear", position: "left", beginAtZero: true, ticks: { color: c.tick }, grid: { color: c.grid } },
            yMarks: { type: "linear", position: "right", beginAtZero: true, max: 100, ticks: { color: c.tick }, grid: { drawOnChartArea: false } },
          },
        },
      })
    );
  } catch (err) {
    console.error("Failed loading correlation chart", err);
  }
}

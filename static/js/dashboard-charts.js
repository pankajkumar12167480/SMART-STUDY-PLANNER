/**
 * Chart.js 4 visualisations and interactive Dashboard widgets (Theme-Aware).
 */
document.addEventListener("DOMContentLoaded", () => {
  initWeeklyActivityChart();
  initDailyGoalRing();
});

function getDashboardThemeColors() {
  const isDark = document.documentElement.getAttribute("data-theme") === "dark";
  return {
    tickColor: isDark ? "#94a3b8" : "#64748b",
    legendColor: isDark ? "#cbd5e1" : "#475569",
    gridColor: isDark ? "rgba(148, 163, 184, 0.12)" : "#f1f5f9",
    plannedColor: isDark ? "#334155" : "#e2e8f0",
    tooltipBg: isDark ? "#020617" : "#0f172a",
  };
}

function initWeeklyActivityChart() {
  const canvas = document.getElementById("weeklyStudyChart");
  const dataNode = document.getElementById("weeklySeriesData");
  if (!canvas || !dataNode || typeof Chart === "undefined") return;

  const initialSeries = JSON.parse(dataNode.textContent);
  const colors = getDashboardThemeColors();
  const ctx = canvas.getContext("2d");

  const chartInstance = new Chart(ctx, {
    type: "bar",
    data: {
      labels: initialSeries.labels,
      datasets: [
        {
          label: "Completed Hours",
          data: initialSeries.completed,
          backgroundColor: "#6366f1",
          borderRadius: 6,
          barPercentage: 0.55,
          categoryPercentage: 0.72,
        },
        {
          label: "Planned Goal",
          data: initialSeries.planned,
          backgroundColor: colors.plannedColor,
          borderRadius: 6,
          barPercentage: 0.55,
          categoryPercentage: 0.72,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: {
          position: "top",
          align: "end",
          labels: {
            usePointStyle: true,
            pointStyle: "circle",
            boxWidth: 8,
            color: colors.legendColor,
            font: { family: "Plus Jakarta Sans, Inter, sans-serif", size: 12, weight: "600" },
          },
        },
        tooltip: {
          backgroundColor: colors.tooltipBg,
          padding: 10,
          cornerRadius: 8,
          callbacks: {
            label: (context) => `${context.dataset.label}: ${context.parsed.y}h`,
          },
        },
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: { color: colors.tickColor, font: { family: "Inter, sans-serif", size: 12 } },
        },
        y: {
          beginAtZero: true,
          suggestedMax: 4,
          border: { display: false },
          grid: { color: colors.gridColor },
          ticks: {
            color: colors.tickColor,
            font: { family: "Inter, sans-serif", size: 12 },
            callback: (value) => `${value}h`,
          },
        },
      },
    },
  });

  window.addEventListener("studyflow:themechange", () => {
    const next = getDashboardThemeColors();
    chartInstance.data.datasets[1].backgroundColor = next.plannedColor;
    chartInstance.options.plugins.legend.labels.color = next.legendColor;
    chartInstance.options.plugins.tooltip.backgroundColor = next.tooltipBg;
    chartInstance.options.scales.x.ticks.color = next.tickColor;
    chartInstance.options.scales.y.ticks.color = next.tickColor;
    chartInstance.options.scales.y.grid.color = next.gridColor;
    chartInstance.update();
  });

  const rangeSelect = document.getElementById("weeklyChartRange");
  if (rangeSelect) {
    rangeSelect.addEventListener("change", async (event) => {
      const days = event.target.value;
      const apiUrl = rangeSelect.dataset.apiUrl;
      if (!apiUrl) return;
      try {
        const res = await fetch(`${apiUrl}?days=${encodeURIComponent(days)}`);
        if (!res.ok) return;
        const payload = await res.json();
        chartInstance.data.labels = payload.labels;
        chartInstance.data.datasets[0].data = payload.completed;
        chartInstance.data.datasets[1].data = payload.planned;
        chartInstance.update();
      } catch (err) {
        console.error("Failed to load study hours chart data", err);
      }
    });
  }
}

function initDailyGoalRing() {
  const ring = document.querySelector(".js-goal-ring");
  if (!ring) return;

  const percent = Math.min(100, Math.max(0, Number(ring.dataset.percent || 0)));
  const radius = Number(ring.getAttribute("r"));
  const circumference = 2 * Math.PI * radius;

  ring.style.strokeDasharray = `${circumference}`;
  ring.style.strokeDashoffset = `${circumference - (percent / 100) * circumference}`;
}

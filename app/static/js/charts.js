// Hjälpare runt Chart.js. x-värden är epoch-ms och formateras till datum.

function jmDateTick(value) {
  return new Date(value).toLocaleDateString("sv-SE", { year: "numeric", month: "short" });
}

function jmLineChart(canvasId, datasets, opts = {}) {
  const el = document.getElementById(canvasId);
  if (!el || !datasets.length) return null;
  return new Chart(el, {
    type: "line",
    data: { datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "nearest", intersect: false },
      scales: {
        x: {
          type: "linear",
          ticks: { callback: jmDateTick, maxTicksLimit: 8 },
        },
        y: {
          title: { display: !!opts.yLabel, text: opts.yLabel || "" },
          beginAtZero: opts.beginAtZero !== false,
        },
      },
      plugins: {
        legend: { display: datasets.length > 1 },
        tooltip: {
          callbacks: {
            title: (items) => jmDateTick(items[0].parsed.x),
          },
        },
      },
    },
  });
}

function jmStackedBar(canvasId, labels, series) {
  const el = document.getElementById(canvasId);
  if (!el || !labels.length) return null;
  return new Chart(el, {
    type: "bar",
    data: { labels, datasets: series },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { stacked: true },
        y: { stacked: true, beginAtZero: true },
      },
    },
  });
}

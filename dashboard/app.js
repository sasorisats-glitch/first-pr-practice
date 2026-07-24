(function () {
  "use strict";

  var RAW = window.DASHBOARD_DATA || window.DASHBOARD_DATA_SAMPLE || { meta: {}, workOrders: [], fleet: [] };
  var IS_SAMPLE = !window.DASHBOARD_DATA;

  var MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];

  // ---------- helpers ----------

  function escapeHtml(s) {
    if (s === null || s === undefined) return "";
    return String(s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function num(v) {
    return typeof v === "number" && !isNaN(v) ? v : null;
  }

  function fmt1(v) {
    var n = num(v);
    return n === null ? "—" : (Math.round(n * 10) / 10).toLocaleString();
  }

  function fmtInt(v) {
    var n = num(v);
    return n === null ? "—" : Math.round(n).toLocaleString();
  }

  function parseDate(s) {
    if (!s) return null;
    var d = new Date(s);
    return isNaN(d.getTime()) ? null : d;
  }

  function monthKey(d) {
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0");
  }

  function monthLabel(key) {
    var parts = key.split("-");
    return MONTHS[parseInt(parts[1], 10) - 1] + " " + parts[0];
  }

  function groupCount(items, keyFn) {
    var map = {};
    items.forEach(function (item) {
      var k = keyFn(item) || "Unspecified";
      map[k] = (map[k] || 0) + 1;
    });
    return map;
  }

  function sortedEntries(map) {
    return Object.keys(map).map(function (k) { return [k, map[k]]; })
      .sort(function (a, b) { return b[1] - a[1]; });
  }

  function statusBadge(status, kind) {
    var s = (status || "").toString().trim().toLowerCase();
    var cls = "neutral";
    if (kind === "repairs") {
      if (s === "completed") cls = "good";
      else if (s === "ongoing") cls = "warning";
      else if (s === "outstanding") cls = "critical";
    } else if (kind === "plant") {
      if (s === "available") cls = "good";
      else if (s === "down") cls = "critical";
    } else if (kind === "fleet") {
      if (s === "active") cls = "good";
      else if (s === "down") cls = "critical";
      else if (s === "tbd") cls = "warning";
    }
    return '<span class="badge ' + cls + '">' + escapeHtml(status || "Unknown") + "</span>";
  }

  // ---------- normalize ----------

  var workOrders = (RAW.workOrders || []).map(function (w) {
    var d = parseDate(w.date);
    return Object.assign({}, w, { _date: d, downtimeHrs: num(w.downtimeHrs), workedHours: num(w.workedHours) });
  });
  var fleet = RAW.fleet || [];

  // ---------- header ----------

  document.getElementById("app-subtitle").textContent =
    (RAW.meta && RAW.meta.sourceFile ? "Source: " + RAW.meta.sourceFile + " · " : "") +
    workOrders.length.toLocaleString() + " work orders · " +
    fleet.length.toLocaleString() + " fleet units" +
    (RAW.meta && RAW.meta.generatedAt ? " · generated " + new Date(RAW.meta.generatedAt).toLocaleString() : "");

  if (IS_SAMPLE) document.getElementById("sample-banner").hidden = false;

  // ---------- tabs ----------

  var tabs = document.querySelectorAll(".tab");
  tabs.forEach(function (tab) {
    tab.addEventListener("click", function () {
      tabs.forEach(function (t) { t.classList.remove("active"); t.setAttribute("aria-selected", "false"); });
      tab.classList.add("active");
      tab.setAttribute("aria-selected", "true");
      ["overview", "fleet", "log", "wip"].forEach(function (name) {
        document.getElementById("panel-" + name).hidden = name !== tab.dataset.tab;
      });
    });
  });

  // ---------- table-view toggle ----------

  document.querySelectorAll(".table-toggle").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var target = btn.dataset.target;
      var chart = document.getElementById("chart-" + target);
      var table = document.getElementById("table-" + target);
      var showingTable = !table.hidden;
      table.hidden = showingTable;
      chart.hidden = !showingTable;
      btn.textContent = showingTable ? "View as table" : "View as chart";
    });
  });

  // ---------- KPIs ----------

  (function renderKpis() {
    var total = workOrders.length;
    var completed = workOrders.filter(function (w) { return (w.repairsStatus || "").toLowerCase() === "completed"; }).length;
    var ongoing = workOrders.filter(function (w) { return (w.repairsStatus || "").toLowerCase() === "ongoing"; }).length;
    var outstanding = workOrders.filter(function (w) { return (w.repairsStatus || "").toLowerCase() === "outstanding"; }).length;
    var open = ongoing + outstanding;
    var totalDowntime = workOrders.reduce(function (s, w) { return s + (w.downtimeHrs || 0); }, 0);
    var avgDowntime = total ? totalDowntime / total : 0;
    var totalWorked = workOrders.reduce(function (s, w) { return s + (w.workedHours || 0); }, 0);

    var activeUnits = fleet.filter(function (f) { return (f.status || "").toLowerCase() === "active"; }).length;
    var downUnits = fleet.filter(function (f) { return (f.status || "").toLowerCase() === "down"; }).length;

    var tiles = [
      { label: "Fleet units", value: fleet.length.toLocaleString(), sub: fleet.length ? activeUnits + " active · " + downUnits + " down" : "no register loaded" },
      { label: "Work orders", value: total.toLocaleString(), sub: "logged in this export" },
      { label: "Total downtime", value: fmtInt(totalDowntime) + " hrs", sub: "avg " + fmt1(avgDowntime) + " hrs / job" },
      { label: "Open repairs", value: open.toLocaleString(), sub: ongoing + " ongoing · " + outstanding + " outstanding", cls: open > 0 ? "status-critical" : "status-good" },
      { label: "Completed", value: completed.toLocaleString(), sub: total ? Math.round((completed / total) * 100) + "% of all jobs" : "", cls: "status-good" },
      { label: "Technician hours logged", value: fmtInt(totalWorked), sub: "total worked hours" }
    ];

    document.getElementById("kpi-grid").innerHTML = tiles.map(function (t) {
      return '<div class="kpi-tile ' + (t.cls || "") + '">' +
        '<div class="kpi-label">' + escapeHtml(t.label) + "</div>" +
        '<div class="kpi-value">' + t.value + "</div>" +
        '<div class="kpi-sub">' + escapeHtml(t.sub) + "</div>" +
        "</div>";
    }).join("");
  })();

  // ---------- bar chart ----------

  function renderBarChart(chartId, tableId, entries, opts) {
    opts = opts || {};
    var valueLabel = opts.valueLabel || "Value";
    var max = entries.reduce(function (m, e) { return Math.max(m, e[1]); }, 0) || 1;
    var chartEl = document.getElementById(chartId);
    var tableEl = document.getElementById(tableId);

    if (!entries.length) {
      chartEl.innerHTML = '<div class="empty-state">No data</div>';
      tableEl.innerHTML = "";
      return;
    }

    chartEl.innerHTML = entries.map(function (e) {
      var pct = Math.max((e[1] / max) * 100, 2);
      return '<div class="bar-row" title="' + escapeHtml(e[0]) + ": " + fmt1(e[1]) + '">' +
        '<div class="bar-label">' + escapeHtml(e[0]) + "</div>" +
        '<div class="bar-track"><div class="bar-fill" style="width:' + pct.toFixed(1) + '%"></div></div>' +
        '<div class="bar-value">' + fmt1(e[1]) + "</div>" +
        "</div>";
    }).join("");

    tableEl.innerHTML = "<table><thead><tr><th>Category</th><th>" + escapeHtml(valueLabel) + "</th></tr></thead><tbody>" +
      entries.map(function (e) { return "<tr><td>" + escapeHtml(e[0]) + "</td><td>" + fmt1(e[1]) + "</td></tr>"; }).join("") +
      "</tbody></table>";
  }

  // ---------- trend (line) chart ----------

  function renderTrendChart(chartId, tableId, series, opts) {
    opts = opts || {};
    var valueLabel = opts.valueLabel || "Value";
    var chartEl = document.getElementById(chartId);
    var tableEl = document.getElementById(tableId);

    if (!series.length) {
      chartEl.innerHTML = '<div class="empty-state">No data</div>';
      tableEl.innerHTML = "";
      return;
    }

    var w = 640, h = 180, padL = 36, padR = 12, padT = 12, padB = 22;
    var plotW = w - padL - padR, plotH = h - padT - padB;
    var maxV = series.reduce(function (m, s) { return Math.max(m, s[1]); }, 0) || 1;
    var stepX = series.length > 1 ? plotW / (series.length - 1) : 0;

    function x(i) { return padL + i * stepX; }
    function y(v) { return padT + plotH - (v / maxV) * plotH; }

    var points = series.map(function (s, i) { return x(i) + "," + y(s[1]); }).join(" ");
    var gridLines = [0, 0.5, 1].map(function (f) {
      var gy = padT + plotH * (1 - f);
      return '<line class="trend-grid" x1="' + padL + '" x2="' + (w - padR) + '" y1="' + gy + '" y2="' + gy + '"/>' +
        '<text class="trend-axis-label" x="4" y="' + (gy + 3) + '">' + fmtInt(maxV * f) + "</text>";
    }).join("");

    var labelEvery = Math.ceil(series.length / 8) || 1;
    var xLabels = series.map(function (s, i) {
      if (i % labelEvery !== 0 && i !== series.length - 1) return "";
      return '<text class="trend-axis-label" text-anchor="middle" x="' + x(i) + '" y="' + (h - 4) + '">' + s[0] + "</text>";
    }).join("");

    var dots = series.map(function (s, i) {
      return '<circle class="trend-dot" r="3" cx="' + x(i) + '" cy="' + y(s[1]) + '" data-i="' + i + '"></circle>';
    }).join("");

    chartEl.innerHTML =
      '<div class="trend-wrap">' +
      '<svg class="trend-svg" viewBox="0 0 ' + w + " " + h + '" preserveAspectRatio="xMidYMid meet">' +
      gridLines +
      '<polyline class="trend-line" points="' + points + '"></polyline>' +
      dots +
      xLabels +
      "</svg>" +
      '<div class="trend-tooltip" id="' + chartId + '-tooltip"></div>' +
      "</div>";

    var tooltip = document.getElementById(chartId + "-tooltip");
    var svg = chartEl.querySelector("svg");
    chartEl.querySelectorAll(".trend-dot").forEach(function (dot) {
      dot.addEventListener("mouseenter", function (evt) {
        var i = parseInt(dot.dataset.i, 10);
        var s = series[i];
        tooltip.textContent = s[0] + ": " + fmt1(s[1]) + " " + valueLabel;
        tooltip.style.opacity = "1";
        var rect = svg.getBoundingClientRect();
        var scaleX = rect.width / w;
        var scaleY = rect.height / h;
        tooltip.style.left = (x(i) * scaleX) + "px";
        tooltip.style.top = (y(s[1]) * scaleY) + "px";
      });
      dot.addEventListener("mouseleave", function () { tooltip.style.opacity = "0"; });
    });

    tableEl.innerHTML = "<table><thead><tr><th>Month</th><th>" + escapeHtml(valueLabel) + "</th></tr></thead><tbody>" +
      series.map(function (s) { return "<tr><td>" + escapeHtml(s[0]) + "</td><td>" + fmt1(s[1]) + "</td></tr>"; }).join("") +
      "</tbody></table>";
  }

  // ---------- overview charts ----------

  (function renderOverviewCharts() {
    // monthly trend
    var byMonthCount = {}, byMonthDowntime = {};
    workOrders.forEach(function (w) {
      if (!w._date) return;
      var k = monthKey(w._date);
      byMonthCount[k] = (byMonthCount[k] || 0) + 1;
      byMonthDowntime[k] = (byMonthDowntime[k] || 0) + (w.downtimeHrs || 0);
    });
    var months = Object.keys(byMonthCount).sort();
    var trendOrders = months.map(function (k) { return [monthLabel(k), byMonthCount[k]]; });
    var trendDowntime = months.map(function (k) { return [monthLabel(k), Math.round(byMonthDowntime[k])]; });
    renderTrendChart("chart-trend-orders", "table-trend-orders", trendOrders, { valueLabel: "work orders" });
    renderTrendChart("chart-trend-downtime", "table-trend-downtime", trendDowntime, { valueLabel: "hours" });

    // downtime by plant type
    var downtimeByType = {};
    workOrders.forEach(function (w) {
      var k = w.plantType || "Unspecified";
      downtimeByType[k] = (downtimeByType[k] || 0) + (w.downtimeHrs || 0);
    });
    var typeEntries = sortedEntries(downtimeByType).map(function (e) { return [e[0], Math.round(e[1])]; }).slice(0, 12);
    renderBarChart("chart-bar-plant-type", "table-bar-plant-type", typeEntries, { valueLabel: "Downtime hours" });

    // work orders by maintenance type
    var maintCounts = groupCount(workOrders, function (w) { return w.maintenanceType; });
    renderBarChart("chart-bar-maint-type", "table-bar-maint-type", sortedEntries(maintCounts), { valueLabel: "Work orders" });

    // top units by downtime
    var downtimeByUnit = {};
    workOrders.forEach(function (w) {
      if (!w.plantNo) return;
      var k = w.plantNo + (w.plantType ? " (" + w.plantType + ")" : "");
      downtimeByUnit[k] = (downtimeByUnit[k] || 0) + (w.downtimeHrs || 0);
    });
    var topUnits = sortedEntries(downtimeByUnit).map(function (e) { return [e[0], Math.round(e[1])]; }).slice(0, 10);
    renderBarChart("chart-bar-top-units", "table-bar-top-units", topUnits, { valueLabel: "Downtime hours" });

    // technician job involvement
    var techCounts = {};
    workOrders.forEach(function (w) {
      if (!w.technicians) return;
      String(w.technicians).split(",").map(function (t) { return t.trim(); }).filter(Boolean).forEach(function (t) {
        techCounts[t] = (techCounts[t] || 0) + 1;
      });
    });
    renderBarChart("chart-bar-technicians", "table-bar-technicians", sortedEntries(techCounts).slice(0, 10), { valueLabel: "Jobs" });
  })();

  // ---------- fleet table ----------

  (function setupFleetTable() {
    var searchEl = document.getElementById("fleet-search");
    var statusEl = document.getElementById("fleet-status-filter");
    var locationEl = document.getElementById("fleet-location-filter");
    var tbody = document.querySelector("#fleet-table tbody");
    var countEl = document.getElementById("fleet-count");

    var statuses = Array.from(new Set(fleet.map(function (f) { return (f.status || "").trim(); }).filter(Boolean))).sort();
    var locations = Array.from(new Set(fleet.map(function (f) { return (f.location || "").trim(); }).filter(Boolean))).sort();
    statuses.forEach(function (s) { statusEl.innerHTML += '<option value="' + escapeHtml(s) + '">' + escapeHtml(s) + "</option>"; });
    locations.forEach(function (l) { locationEl.innerHTML += '<option value="' + escapeHtml(l) + '">' + escapeHtml(l) + "</option>"; });

    function render() {
      var q = searchEl.value.trim().toLowerCase();
      var statusFilter = statusEl.value;
      var locationFilter = locationEl.value;

      var rows = fleet.filter(function (f) {
        if (statusFilter && (f.status || "").trim() !== statusFilter) return false;
        if (locationFilter && (f.location || "").trim() !== locationFilter) return false;
        if (q) {
          var hay = [f.unitNo, f.desc, f.model, f.make, f.location, f.endUser, f.serialNo].join(" ").toLowerCase();
          if (hay.indexOf(q) === -1) return false;
        }
        return true;
      });

      countEl.textContent = rows.length.toLocaleString() + " of " + fleet.length.toLocaleString() + " units";

      tbody.innerHTML = rows.length ? rows.map(function (f) {
        return "<tr>" +
          "<td>" + escapeHtml(f.unitNo) + "</td>" +
          "<td>" + escapeHtml(f.desc) + "</td>" +
          "<td>" + escapeHtml(f.model) + "</td>" +
          "<td>" + escapeHtml(f.make) + "</td>" +
          "<td>" + escapeHtml(f.location) + "</td>" +
          "<td>" + escapeHtml(f.endUser) + "</td>" +
          "<td>" + statusBadge(f.status, "fleet") + "</td>" +
          "</tr>";
      }).join("") : '<tr><td colspan="7"><div class="empty-state">No matching units</div></td></tr>';
    }

    [searchEl, statusEl, locationEl].forEach(function (el) { el.addEventListener("input", render); });
    render();
  })();

  // ---------- maintenance log table ----------

  (function setupLogTable() {
    var searchEl = document.getElementById("log-search");
    var typeEl = document.getElementById("log-type-filter");
    var statusEl = document.getElementById("log-status-filter");
    var tbody = document.querySelector("#log-table tbody");
    var countEl = document.getElementById("log-count");
    var pagerEl = document.getElementById("log-pager");
    var pageSize = 50;
    var page = 1;

    var types = Array.from(new Set(workOrders.map(function (w) { return (w.plantType || "").trim(); }).filter(Boolean))).sort();
    var statuses = Array.from(new Set(workOrders.map(function (w) { return (w.repairsStatus || "").trim(); }).filter(Boolean))).sort();
    types.forEach(function (t) { typeEl.innerHTML += '<option value="' + escapeHtml(t) + '">' + escapeHtml(t) + "</option>"; });
    statuses.forEach(function (s) { statusEl.innerHTML += '<option value="' + escapeHtml(s) + '">' + escapeHtml(s) + "</option>"; });

    var sorted = workOrders.slice().sort(function (a, b) {
      return (b._date ? b._date.getTime() : 0) - (a._date ? a._date.getTime() : 0);
    });

    function filtered() {
      var q = searchEl.value.trim().toLowerCase();
      var typeFilter = typeEl.value;
      var statusFilter = statusEl.value;
      return sorted.filter(function (w) {
        if (typeFilter && (w.plantType || "").trim() !== typeFilter) return false;
        if (statusFilter && (w.repairsStatus || "").trim() !== statusFilter) return false;
        if (q) {
          var hay = [w.plantNo, w.plantType, w.problem, w.technicians, w.supervisor, w.remarks].join(" ").toLowerCase();
          if (hay.indexOf(q) === -1) return false;
        }
        return true;
      });
    }

    function render() {
      var rows = filtered();
      var totalPages = Math.max(1, Math.ceil(rows.length / pageSize));
      if (page > totalPages) page = totalPages;
      var start = (page - 1) * pageSize;
      var pageRows = rows.slice(start, start + pageSize);

      countEl.textContent = rows.length.toLocaleString() + " of " + workOrders.length.toLocaleString() + " work orders";

      tbody.innerHTML = pageRows.length ? pageRows.map(function (w) {
        return "<tr>" +
          "<td>" + (w._date ? w._date.toLocaleDateString() : "—") + "</td>" +
          "<td>" + escapeHtml(w.plantNo) + "</td>" +
          "<td>" + escapeHtml(w.plantType) + "</td>" +
          "<td>" + escapeHtml(w.problem) + "</td>" +
          "<td>" + escapeHtml(w.maintenanceType) + "</td>" +
          "<td>" + statusBadge(w.repairsStatus, "repairs") + "</td>" +
          "<td>" + fmt1(w.downtimeHrs) + "</td>" +
          "<td>" + escapeHtml(w.supervisor) + "</td>" +
          "</tr>";
      }).join("") : '<tr><td colspan="8"><div class="empty-state">No matching work orders</div></td></tr>';

      pagerEl.innerHTML =
        '<button id="log-prev" ' + (page <= 1 ? "disabled" : "") + '>Prev</button>' +
        "<span>Page " + page + " of " + totalPages + "</span>" +
        '<button id="log-next" ' + (page >= totalPages ? "disabled" : "") + '>Next</button>';
      var prevBtn = document.getElementById("log-prev");
      var nextBtn = document.getElementById("log-next");
      if (prevBtn) prevBtn.addEventListener("click", function () { page--; render(); });
      if (nextBtn) nextBtn.addEventListener("click", function () { page++; render(); });
    }

    [searchEl, typeEl, statusEl].forEach(function (el) {
      el.addEventListener("input", function () { page = 1; render(); });
    });
    render();
  })();

  // ---------- work in progress table ----------

  (function setupWipTable() {
    var tbody = document.querySelector("#wip-table tbody");
    var summaryEl = document.getElementById("wip-summary");

    var openOrders = workOrders.filter(function (w) {
      var s = (w.repairsStatus || "").toLowerCase();
      return s === "ongoing" || s === "outstanding";
    }).sort(function (a, b) { return (b.downtimeHrs || 0) - (a.downtimeHrs || 0); });

    summaryEl.textContent = openOrders.length
      ? openOrders.length + " work order(s) currently ongoing or outstanding, sorted by downtime so far."
      : "No open (ongoing or outstanding) work orders in this export.";

    tbody.innerHTML = openOrders.length ? openOrders.map(function (w) {
      return "<tr>" +
        "<td>" + escapeHtml(w.plantNo) + "</td>" +
        "<td>" + escapeHtml(w.plantType) + "</td>" +
        "<td>" + escapeHtml(w.problem) + "</td>" +
        "<td>" + statusBadge(w.repairsStatus, "repairs") + "</td>" +
        "<td>" + escapeHtml(w.partsOrderStatus || "—") + "</td>" +
        "<td>" + (w.downtimeDisplay ? escapeHtml(w.downtimeDisplay) : fmt1(w.downtimeHrs) + " hrs") + "</td>" +
        "<td>" + escapeHtml(w.supervisor) + "</td>" +
        "<td>" + escapeHtml(w.remarks) + "</td>" +
        "</tr>";
    }).join("") : '<tr><td colspan="8"><div class="empty-state">Nothing outstanding — fleet is fully up to date.</div></td></tr>';
  })();

})();

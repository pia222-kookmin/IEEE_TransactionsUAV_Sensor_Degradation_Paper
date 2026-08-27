// Interactive AI Research Dashboard Frontend Logic (Phase 10)

let allPapers = [];
let radarChartInstance = null;
let trendChartInstance = null;
let d3Simulation = null;

document.addEventListener("DOMContentLoaded", () => {
  setupNavigation();
  loadOverviewData();
  loadPapersData();
  loadGraphData();
  loadExperimentsData();
});

// 1. Navigation Setup
function setupNavigation() {
  const navItems = document.querySelectorAll(".nav-item");
  navItems.forEach(item => {
    item.addEventListener("click", () => {
      navItems.forEach(n => n.classList.remove("active"));
      item.classList.add("active");

      const tabId = item.getAttribute("data-tab");
      document.querySelectorAll(".tab-content").forEach(tab => tab.classList.remove("active"));
      document.getElementById(`tab-${tabId}`).classList.add("active");

      // Update Header Title
      const titles = {
        overview: "Research Overview",
        explorer: "Paper Explorer",
        graph: "Interactive Research Graph",
        experiments: "Experiment Dashboard"
      };
      document.getElementById("pageTitle").innerText = titles[tabId] || "Research Dashboard";
    });
  });
}

// 2. Load Overview Data
async function loadOverviewData() {
  try {
    const res = await fetch("/api/overview");
    const data = await res.json();

    document.getElementById("kpiTotalPapers").innerText = data.total_papers || 0;
    document.getElementById("kpiTier1Papers").innerText = data.tier1_core_papers || 0;
    document.getElementById("kpiTotalGaps").innerText = data.total_research_gaps || 0;
    document.getElementById("kpiTopScore").innerText = (data.top_proposal_score || 0) + " / 100";

    // Top Proposal Hero
    const top = data.top_proposal || {};
    document.getElementById("heroTitle").innerText = top.title || "Cross-Modal Sensor Degradation Diagnosis";
    document.getElementById("heroHypothesis").innerText = top.hypothesis || "";
    document.getElementById("heroScore").innerText = `Score: ${top.overall_score || 81.8} / 100`;

    // Render Radar Chart
    renderRadarChart(top);

    // Render Trends Bar Chart
    renderTrendChart(data.year_distribution || {});

    // Render Research Gaps
    const gapsContainer = document.getElementById("gapsContainer");
    gapsContainer.innerHTML = "";
    (data.research_gaps || []).forEach(gap => {
      const div = document.createElement("div");
      div.className = "gap-item";
      div.innerHTML = `
        <div class="gap-title">${gap.gap_id.toUpperCase()}: ${gap.title}</div>
        <div class="gap-desc">${gap.description}</div>
      `;
      gapsContainer.appendChild(div);
    });
  } catch (err) {
    console.error("Failed to load overview data:", err);
  }
}

// 3. Render Radar Chart (Top Proposal)
function renderRadarChart(proposal) {
  const ctx = document.getElementById("proposalRadarChart").getContext("2d");
  if (radarChartInstance) radarChartInstance.destroy();

  radarChartInstance = new Chart(ctx, {
    type: "radar",
    data: {
      labels: ["Novelty", "Feasibility", "Impact", "Data Fit", "Benefit", "Simplicity"],
      datasets: [{
        label: "Evaluation Dimensions",
        data: [
          proposal.novelty || 93,
          proposal.feasibility || 76,
          proposal.impact || 88,
          85,
          90,
          100 - (proposal.difficulty || 60)
        ],
        backgroundColor: "rgba(6, 182, 212, 0.2)",
        borderColor: "#06B6D4",
        pointBackgroundColor: "#06B6D4",
        pointBorderColor: "#fff"
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        r: {
          angleLines: { color: "rgba(255, 255, 255, 0.1)" },
          grid: { color: "rgba(255, 255, 255, 0.1)" },
          pointLabels: { color: "#94A3B8", font: { size: 10 } },
          ticks: { display: false, min: 0, max: 100 }
        }
      },
      plugins: {
        legend: { display: false }
      }
    }
  });
}

// 4. Render Trend Bar Chart
function renderTrendChart(yearDist) {
  const ctx = document.getElementById("trendBarChart").getContext("2d");
  if (trendChartInstance) trendChartInstance.destroy();

  const labels = Object.keys(yearDist);
  const counts = Object.values(yearDist);

  trendChartInstance = new Chart(ctx, {
    type: "bar",
    data: {
      labels: labels,
      datasets: [{
        label: "Indexed Publications",
        data: counts,
        backgroundColor: "rgba(99, 102, 241, 0.6)",
        borderColor: "#6366F1",
        borderWidth: 1,
        borderRadius: 4
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: {
          grid: { color: "rgba(255, 255, 255, 0.05)" },
          ticks: { color: "#94A3B8" }
        },
        x: {
          grid: { display: false },
          ticks: { color: "#94A3B8" }
        }
      },
      plugins: {
        legend: { display: false }
      }
    }
  });
}

// 5. Load Papers Data & Explorer Table
async function loadPapersData() {
  try {
    const res = await fetch("/api/papers?limit=100");
    allPapers = await res.json();
    renderPapersTable(allPapers);
  } catch (err) {
    console.error("Failed to load papers:", err);
  }
}

function renderPapersTable(papers) {
  const tbody = document.getElementById("papersTableBody");
  tbody.innerHTML = "";

  papers.forEach(p => {
    const tr = document.createElement("tr");
    const isTier1 = p.tier === "tier_1_core";
    tr.innerHTML = `
      <td><code>${p.paper_id.substring(0, 16)}...</code></td>
      <td><strong>${p.title}</strong></td>
      <td><span class="badge ${isTier1 ? 'badge-gold' : ''}">${p.tier}</span></td>
      <td>${p.venue} (${p.year})</td>
      <td><strong>${p.score}</strong></td>
      <td><button class="btn" onclick="openPaperModal('${p.paper_id}')">상세분석</button></td>
    `;
    tbody.appendChild(tr);
  });
}

function filterPapers() {
  const q = document.getElementById("paperSearchInput").value.toLowerCase();
  const tier = document.getElementById("tierFilter").value;

  const filtered = allPapers.filter(p => {
    const matchQ = !q || p.title.toLowerCase().includes(q) || p.paper_id.toLowerCase().includes(q);
    const matchTier = tier === "all" || p.tier === tier;
    return matchQ && matchTier;
  });

  renderPapersTable(filtered);
}

// 6. Paper Modal
async function openPaperModal(paperId) {
  const modal = document.getElementById("paperModal");
  const modalBody = document.getElementById("modalBody");
  modalBody.innerHTML = "<p>Loading structured 12-factor analysis...</p>";
  modal.classList.remove("hidden");

  try {
    const res = await fetch(`/api/papers/${paperId}`);
    const data = await res.json();

    document.getElementById("modalTitle").innerText = data.title;
    modalBody.innerHTML = `
      <div style="margin-bottom: 1rem;">
        <span class="badge badge-gold">${data.tier}</span>
        <span style="color: #94A3B8; font-size: 0.85rem; margin-left: 0.5rem;">${data.venue} (${data.year})</span>
      </div>
      <div style="background: rgba(255,255,255,0.03); padding: 1rem; border-radius: 8px; margin-bottom: 1rem;">
        <strong>10s Summary:</strong>
        <p style="color: #94A3B8; font-size: 0.9rem; margin-top: 0.3rem;">${data.summary_10s}</p>
      </div>
      <h4 style="margin-bottom: 0.5rem; color: #06B6D4;">12-Factor Core Extractions:</h4>
      <ul style="list-style: none; display: flex; flex-direction: column; gap: 0.5rem; font-size: 0.85rem;">
        <li><strong style="color: #A855F7;">[Problem]:</strong> ${data.problem}</li>
        <li><strong style="color: #10B981;">[Method]:</strong> ${data.method}</li>
        <li><strong style="color: #F59E0B;">[Datasets]:</strong> ${Array.isArray(data.datasets) ? data.datasets.join(", ") : data.datasets}</li>
        <li><strong style="color: #EF4444;">[Limitations]:</strong> ${data.limitations}</li>
      </ul>
    `;
  } catch (err) {
    modalBody.innerHTML = "<p>Failed to load paper details.</p>";
  }
}

function closeModal(event) {
  if (event && event.target !== event.currentTarget) return;
  document.getElementById("paperModal").classList.add("hidden");
}

// 7. Interactive D3.js Knowledge Graph
async function loadGraphData() {
  const container = document.getElementById("d3GraphCanvas");
  container.innerHTML = "";
  const width = container.clientWidth || 800;
  const height = container.clientHeight || 550;

  try {
    const res = await fetch("/api/graph");
    const graphData = await res.json();

    const svg = d3.select("#d3GraphCanvas")
      .append("svg")
      .attr("width", "100%")
      .attr("height", "100%")
      .attr("viewBox", [0, 0, width, height]);

    const g = svg.append("g");

    // Zoom setup
    svg.call(d3.zoom().on("zoom", (event) => {
      g.attr("transform", event.transform);
    }));

    // Nodes & Links mapping
    const nodes = (graphData.nodes || []).slice(0, 150);
    const links = (graphData.edges || []).filter(e => 
      nodes.some(n => n.id === e.source) && nodes.some(n => n.id === e.target)
    );

    const simulation = d3.forceSimulation(nodes)
      .force("link", d3.forceLink(links).id(d => d.id).distance(60))
      .force("charge", d3.forceManyBody().strength(-120))
      .force("center", d3.forceCenter(width / 2, height / 2));

    const link = g.append("g")
      .attr("stroke", "rgba(255,255,255,0.15)")
      .attr("stroke-width", 1.2)
      .selectAll("line")
      .data(links)
      .join("line");

    const colorMap = {
      paper: "#06B6D4",
      method: "#A855F7",
      dataset: "#10B981",
      gap: "#F59E0B"
    };

    const node = g.append("g")
      .selectAll("circle")
      .data(nodes)
      .join("circle")
      .attr("r", d => d.node_type === "paper" ? 7 : 5)
      .attr("fill", d => colorMap[d.node_type] || "#6366F1")
      .call(d3.drag()
        .on("start", dragstarted)
        .on("drag", dragged)
        .on("end", dragended));

    node.append("title")
      .text(d => `[${d.node_type.toUpperCase()}]\n${d.label}`);

    simulation.on("tick", () => {
      link
        .attr("x1", d => d.source.x)
        .attr("y1", d => d.source.y)
        .attr("x2", d => d.target.x)
        .attr("y2", d => d.target.y);

      node
        .attr("cx", d => d.x)
        .attr("cy", d => d.y);
    });

    function dragstarted(event) {
      if (!event.active) simulation.alphaTarget(0.3).restart();
      event.subject.fx = event.subject.x;
      event.subject.fy = event.subject.y;
    }

    function dragged(event) {
      event.subject.fx = event.x;
      event.subject.fy = event.y;
    }

    function dragended(event) {
      if (!event.active) simulation.alphaTarget(0);
      event.subject.fx = null;
      event.subject.fy = null;
    }
  } catch (err) {
    console.error("Failed to render graph:", err);
  }
}

// 8. Load Experiments Data
async function loadExperimentsData() {
  try {
    const res = await fetch("/api/experiments");
    const data = await res.json();

    document.getElementById("expRunning").innerText = data.status_summary.running || 0;
    document.getElementById("expCompleted").innerText = data.status_summary.completed || 0;
    document.getElementById("expFailed").innerText = data.status_summary.failed || 0;

    const tbody = document.getElementById("experimentsTableBody");
    tbody.innerHTML = "";
    (data.best_results || []).forEach(exp => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td><strong>${exp.model_name}</strong></td>
        <td>${exp.dataset}</td>
        <td>${exp.rmse_error}</td>
        <td><strong>${exp.f1_score}</strong></td>
        <td>${exp.latency}</td>
        <td><span class="badge ${exp.status.includes('SOTA') ? 'badge-gold' : ''}">${exp.status}</span></td>
      `;
      tbody.appendChild(tr);
    });
  } catch (err) {
    console.error("Failed to load experiments:", err);
  }
}

function refreshDashboard() {
  loadOverviewData();
  loadPapersData();
  loadGraphData();
  loadExperimentsData();
}

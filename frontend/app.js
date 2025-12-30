const API = "http://localhost:4000/api";

let barChart = null;
let donutChart = null;

// ---------- LOAD INITIAL DATA ----------
async function loadInitial() {
  await loadTotal();
  await loadTable();
  await loadCharts();
}

// ---------- TOTAL ----------
async function loadTotal() {
  const res = await fetch(`${API}/total`);
  const data = await res.json();
  document.getElementById("total").innerText = data.total;
}

// ---------- TABLE ----------
async function loadTable() {
  const res = await fetch(`${API}/detections`);
  const data = await res.json();

  const body = document.getElementById("tableBody");
  body.innerHTML = "";

  data.forEach(addRow);
}

// ---------- CHARTS ----------
async function loadCharts() {
  const res = await fetch(`${API}/stats`);
  const stats = await res.json();

  const labels = stats.map(s => s._id);
  const values = stats.map(s => s.count);

  // Bar chart
  barChart = new Chart(document.getElementById("statsChart"), {
    type: "bar",
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: "#22c55e"
      }]
    },
    options: { responsive: true, plugins: { legend: { display: false } } }
  });

  // Donut chart
  const colors = ["#22c55e", "#f59e0b", "#3b82f6", "#ef4444", "#a855f7", "#f43f5e"];
  donutChart = new Chart(document.getElementById("donutChart"), {
    type: "doughnut",
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: colors.slice(0, labels.length)
      }]
    },
    options: { responsive: true, plugins: { legend: { position: "bottom" } } }
  });
}

// ---------- UPDATE TABLE ROW ----------
function addRow(d, prepend = false) {
  const body = document.getElementById("tableBody");
  const row = document.createElement("tr");

  row.innerHTML = `
    <td>${d.class_name}</td>
    <td>${(d.confidence * 100).toFixed(1)}%</td>
    <td>${new Date(d.timestamp).toLocaleString()}</td>
  `;

  if (prepend) body.prepend(row);
  else body.appendChild(row);
}

// ---------- UPDATE CHARTS ----------
async function updateCharts() {
  const res = await fetch(`${API}/stats`);
  const stats = await res.json();

  const labels = stats.map(s => s._id);
  const values = stats.map(s => s.count);

  // Update bar chart
  barChart.data.labels = labels;
  barChart.data.datasets[0].data = values;
  barChart.update();

  // Update donut chart
  const colors = ["#22c55e", "#f59e0b", "#3b82f6", "#ef4444", "#a855f7", "#f43f5e"];
  donutChart.data.labels = labels;
  donutChart.data.datasets[0].data = values;
  donutChart.data.datasets[0].backgroundColor = colors.slice(0, labels.length);
  donutChart.update();
}

// ---------- AUTO REFRESH ----------
async function refreshAll() {
  await loadTotal();
  await loadTable();
  await updateCharts();
}

// ---------- START ----------
loadInitial();
setInterval(refreshAll, 3000); // refresh every 3 seconds

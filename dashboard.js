// Polls the backend every 2 seconds and refreshes the status badge
// and attendance table without a full page reload.

async function refreshState() {
  try {
    const res = await fetch("/api/state");
    const state = await res.json();
    const badge = document.getElementById("status-badge");
    badge.textContent = state.status.charAt(0).toUpperCase() + state.status.slice(1);
    badge.className = "status-badge " + state.status;
  } catch (err) {
    console.error("state refresh failed", err);
  }
}

async function refreshAttendance() {
  try {
    const res = await fetch("/api/attendance?limit=50");
    const records = await res.json();
    const tbody = document.querySelector("#attendance-table tbody");
    tbody.innerHTML = records
      .map(
        (r) => `
        <tr>
          <td>${r.student}</td>
          <td>${r.roll_number}</td>
          <td>${r.timestamp}</td>
          <td>${r.status}</td>
        </tr>`
      )
      .join("");
  } catch (err) {
    console.error("attendance refresh failed", err);
  }
}

setInterval(refreshState, 2000);
setInterval(refreshAttendance, 4000);

const API_URL = "http://127.0.0.1:8000";

const ticketForm = document.getElementById("ticketForm");
const alertTable = document.getElementById("alertTable");
const evaluationResult = document.getElementById("evaluationResult");

async function loadAlerts() {
    try {
        const response = await fetch(`${API_URL}/alerts`);

        if (!response.ok) {
            throw new Error("Gagal mengambil data alert");
        }

        const alerts = await response.json();

        alertTable.innerHTML = "";

        const values = Object.entries(alerts);

        document.getElementById("totalAlerts").textContent = values.length;
        document.getElementById("awaitingApproval").textContent =
            values.filter(([id, alert]) => alert.status === "awaiting_approval").length;
        document.getElementById("approved").textContent =
            values.filter(([id, alert]) => alert.status === "approved").length;
        document.getElementById("rejected").textContent =
            values.filter(([id, alert]) => alert.status === "rejected").length;

        if (values.length === 0) {
            alertTable.innerHTML =
                '<tr><td colspan="4">Belum ada escalation alert.</td></tr>';
            return;
        }

        for (const [alertId, alert] of values) {
            const row = document.createElement("tr");

            const ticketCell = document.createElement("td");
            ticketCell.textContent = alert.ticket_id;

            const ageCell = document.createElement("td");
            ageCell.textContent = alert.age_hours;

            const statusCell = document.createElement("td");
            statusCell.textContent = alert.status;

            const actionCell = document.createElement("td");

            if (alert.status === "awaiting_approval") {
                const approveButton = document.createElement("button");
                approveButton.textContent = "Approve";
                approveButton.className = "action-button";
                approveButton.addEventListener("click", () => processApproval(alertId, true));

                const rejectButton = document.createElement("button");
                rejectButton.textContent = "Reject";
                rejectButton.className = "action-button reject-button";
                rejectButton.addEventListener("click", () => processApproval(alertId, false));

                actionCell.append(approveButton, rejectButton);
            } else {
                actionCell.textContent = "-";
            }

            row.append(ticketCell, ageCell, statusCell, actionCell);
            alertTable.appendChild(row);
        }
    } catch (error) {
        alertTable.innerHTML =
            '<tr><td colspan="4">API tidak terhubung. Pastikan FastAPI berjalan.</td></tr>';
        console.error(error);
    }
}

async function processApproval(alertId, approved) {
    try {
        const response = await fetch(
            `${API_URL}/approve/${alertId}`,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ approved })
            }
        );

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Gagal memproses persetujuan");
        }

        alert(`Alert berhasil diproses: ${result.status}`);
        await loadAlerts();
    } catch (error) {
        alert(error.message);
    }
}

ticketForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const ticketId = document.getElementById("ticketId").value.trim();
    const status = document.getElementById("ticketStatus").value;
    const createdAt = document.getElementById("createdAt").value;

    if (!createdAt) {
        alert("Masukkan tanggal dan waktu tiket dibuat.");
        return;
    }

    const payload = {
        ticket_id: ticketId,
        status: status,
        created_at: new Date(createdAt).toISOString()
    };

    try {
        const response = await fetch(`${API_URL}/evaluate`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(payload)
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Evaluasi tiket gagal");
        }

        evaluationResult.textContent =
            `Decision: ${result.decision} | Age: ${result.age_hours} hours`;

        ticketForm.reset();
        await loadAlerts();

    } catch (error) {
        evaluationResult.textContent = `Error: ${error.message}`;
    }
});

document.getElementById("refreshButton").addEventListener("click", loadAlerts);

loadAlerts();

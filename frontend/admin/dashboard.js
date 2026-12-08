
const API_URL = "http://127.0.0.1:8000";

const tableBody = document.getElementById("bookings-table");
const dashboardMessage = document.getElementById("dashboard-message");

const totalBookings = document.getElementById("total-bookings");
const pendingBookings = document.getElementById("pending-bookings");
const confirmedBookings = document.getElementById("confirmed-bookings");
const rejectedBookings = document.getElementById("rejected-bookings");

function showMessage(message) {
    dashboardMessage.textContent = message;
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[character]);
}

async function checkAdminSession() {
    const response = await fetch(`${API_URL}/admin/me`, {
        credentials: "include"
    });

    if (!response.ok) {
        window.location.href = "index.html";
        return false;
    }

    return true;
}

async function loadBookings() {
    try {
        const response = await fetch(`${API_URL}/bookings`, {
            credentials: "include"
        });

        if (response.status === 401) {
            window.location.href = "index.html";
            return;
        }

        if (!response.ok) {
            throw new Error("Could not load bookings.");
        }

        const result = await response.json();
        const bookings = result.bookings;

        totalBookings.textContent = bookings.length;
        pendingBookings.textContent =
            bookings.filter(item => item.status === "pending").length;
        confirmedBookings.textContent =
            bookings.filter(item => item.status === "confirmed").length;
        rejectedBookings.textContent =
            bookings.filter(item => item.status === "rejected").length;

        if (bookings.length === 0) {
            tableBody.innerHTML = `
                <tr>
                    <td colspan="6" class="empty-state">
                        No appointment enquiries yet.
                    </td>
                </tr>
            `;
            return;
        }

        tableBody.innerHTML = bookings.map(booking => {
            const status = escapeHTML(booking.status);

            return `
                <tr>
                    <td>
                        <strong>${escapeHTML(booking.name)}</strong><br>
                        ${escapeHTML(booking.phone)}
                    </td>
                    <td>${escapeHTML(booking.hairstyle)}</td>
                    <td>${escapeHTML(booking.appointment_type)}</td>
                    <td>${escapeHTML(booking.preferred_date)}</td>
                    <td>
                        <span class="status ${status}">${status}</span>
                    </td>
                    <td>
                        ${status !== "confirmed" ? `
                            <button class="action-button confirm"
                                data-id="${booking.id}"
                                data-status="confirmed">
                                Confirm
                            </button>
                        ` : ""}
                        ${status !== "rejected" ? `
                            <button class="action-button reject"
                                data-id="${booking.id}"
                                data-status="rejected">
                                Reject
                            </button>
                        ` : ""}
                    </td>
                </tr>
            `;
        }).join("");

    } catch (error) {
        showMessage(error.message);
    }
}

async function updateBookingStatus(bookingId, status) {
    const action = status === "confirmed" ? "confirm" : "reject";

    if (!window.confirm(`Are you sure you want to ${action} this booking?`)) {
        return;
    }

    try {
        const response = await fetch(
            `${API_URL}/bookings/${bookingId}/status`,
            {
                method: "PATCH",
                credentials: "include",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ status })
            }
        );

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Could not update booking.");
        }

        showMessage(`Booking #${bookingId} has been ${status}.`);
        await loadBookings();

    } catch (error) {
        showMessage(error.message);
    }
}

tableBody.addEventListener("click", event => {
    const button = event.target.closest("button[data-id]");

    if (!button) return;

    updateBookingStatus(
        button.dataset.id,
        button.dataset.status
    );
});

document.getElementById("refresh-button").addEventListener(
    "click",
    loadBookings
);

document.getElementById("logout-button").addEventListener(
    "click",
    async () => {
        try {
            await fetch(`${API_URL}/admin/logout`, {
                method: "POST",
                credentials: "include"
            });
        } finally {
            window.location.href = "index.html";
        }
    }
);

async function startDashboard() {
    const loggedIn = await checkAdminSession();

    if (loggedIn) {
        await loadBookings();
    }
}

startDashboard();

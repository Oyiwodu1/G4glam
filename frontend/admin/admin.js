
const API_URL = "http://127.0.0.1:8000";

const loginForm = document.getElementById("login-form");
const loginMessage = document.getElementById("login-message");
const loginButton = document.getElementById("login-button");

loginForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    const username = document.getElementById("username").value.trim();
    const password = document.getElementById("password").value;

    loginButton.disabled = true;
    loginButton.textContent = "SIGNING IN...";
    loginMessage.textContent = "";

    try {
        const response = await fetch(`${API_URL}/admin/login`, {
            method: "POST",
            credentials: "include",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                username: username,
                password: password
            })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Login failed.");
        }

        loginMessage.style.color = "#d4af37";
        loginMessage.textContent = "Login successful! Opening dashboard...";

        window.location.href = "dashboard.html";

    } catch (error) {
        loginMessage.style.color = "#ff7777";
        loginMessage.textContent =
            error.message === "Failed to fetch"
                ? "Cannot connect to the server. Please try again."
                : error.message;

    } finally {
        loginButton.disabled = false;
        loginButton.textContent = "SIGN IN";
    }
});

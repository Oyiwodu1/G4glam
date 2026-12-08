
// G4GLAM WhatsApp Business number
const whatsappNumber = "2348113276445";

// Backend API address
const API_URL = "http://127.0.0.1:8000";

// Mobile navigation
const menuToggle = document.getElementById("menu-toggle");
const navLinks = document.getElementById("nav-links");

if (menuToggle && navLinks) {
    menuToggle.addEventListener("click", () => {
        const isExpanded =
            menuToggle.getAttribute("aria-expanded") === "true";

        menuToggle.setAttribute("aria-expanded", String(!isExpanded));
        navLinks.classList.toggle("active");
    });

    navLinks.querySelectorAll("a").forEach(link => {
        link.addEventListener("click", () => {
            navLinks.classList.remove("active");
            menuToggle.setAttribute("aria-expanded", "false");
        });
    });
}

// Automatically update copyright year
const yearElement = document.getElementById("year");

if (yearElement) {
    yearElement.textContent = new Date().getFullYear();
}

// Prevent customers from selecting a past appointment date
const dateInput = document.getElementById("appointment-date");

if (dateInput) {
    const today = new Date();

    const localDate = new Date(
        today.getTime() - today.getTimezoneOffset() * 60000
    ).toISOString().split("T")[0];

    dateInput.min = localDate;
}

// Submit appointment enquiry to the backend
const bookingForm = document.getElementById("booking-form");
const formMessage = document.getElementById("form-message");

if (bookingForm) {
    bookingForm.addEventListener("submit", async function (event) {
        event.preventDefault();

        if (!bookingForm.reportValidity()) {
            return;
        }

        const name = document.getElementById("customer-name").value.trim();
        const phone = document.getElementById("customer-phone").value.trim();
        const hairstyle = document.getElementById("hairstyle").value;
        const appointmentType =
            document.getElementById("appointment-type").value;
        const date = document.getElementById("appointment-date").value;
        const details =
            document.getElementById("extra-details").value.trim();

        const bookingData = {
            name: name,
            phone: phone,
            hairstyle: hairstyle,
            appointment_type: appointmentType,
            preferred_date: date,
            details: details
        };

        const whatsappMessage = `
Hello G4GLAM! I have submitted an appointment enquiry.

Name: ${name}
Phone Number: ${phone}
Preferred Hairstyle: ${hairstyle}
Appointment Type: ${appointmentType}
Preferred Date: ${date}
Additional Details: ${details || "None"}

Please confirm your availability and price. Thank you!
        `.trim();

        const whatsappURL =
            `https://wa.me/${whatsappNumber}?text=${encodeURIComponent(whatsappMessage)}`;

        // Open a tab during the click so the browser does not block it later
        const whatsappWindow = window.open("about:blank", "_blank");

        const submitButton = bookingForm.querySelector(
            'button[type="submit"]'
        );

        if (submitButton) {
            submitButton.disabled = true;
            submitButton.textContent = "Submitting...";
        }

        if (formMessage) {
            formMessage.textContent = "Saving your appointment enquiry...";
        }

        try {
            const response = await fetch(`${API_URL}/bookings`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(bookingData)
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(
                    result.detail
                        ? JSON.stringify(result.detail)
                        : "Unable to save your enquiry."
                );
            }

            if (formMessage) {
                formMessage.textContent =
                    `Your enquiry has been saved successfully! Reference: ${result.booking_id}. Opening WhatsApp...`;
            }

            // Continue to WhatsApp after the backend saves the enquiry
            if (whatsappWindow) {
                whatsappWindow.location.href = whatsappURL;
            } else {
                window.location.href = whatsappURL;
            }

            bookingForm.reset();

        } catch (error) {
            console.error("Booking error:", error);

            if (whatsappWindow) {
                whatsappWindow.close();
            }

            if (formMessage) {
                formMessage.textContent =
                    "Sorry, we could not save your enquiry. Please check your connection and try again.";
            }

        } finally {
            if (submitButton) {
                submitButton.disabled = false;
                submitButton.textContent = "Continue to WhatsApp";
            }
        }
    });
}

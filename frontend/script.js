
// G4GLAM WhatsApp Business number
const whatsappNumber = "2348113276445";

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

// Send appointment enquiry to WhatsApp
const bookingForm = document.getElementById("booking-form");
const formMessage = document.getElementById("form-message");

if (bookingForm) {
    bookingForm.addEventListener("submit", function (event) {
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

        const message = `
Hello G4GLAM! I would like to make an appointment enquiry.

Name: ${name}
Phone Number: ${phone}
Preferred Hairstyle: ${hairstyle}
Appointment Type: ${appointmentType}
Preferred Date: ${date}

Additional Details: ${details || "None"}

Please let me know your availability and the price. Thank you!
        `.trim();

        const whatsappURL =
            `https://wa.me/${whatsappNumber}?text=${encodeURIComponent(message)}`;

        if (formMessage) {
            formMessage.textContent =
                "Opening WhatsApp. Please send your prepared enquiry to G4GLAM.";
        }

        window.open(whatsappURL, "_blank", "noopener,noreferrer");
    });
}

# G4GLAM — Hair Salon Management & Booking Platform

<p align="center">
  **WE STYLE YOU SMILE**
</p>

A full-stack web application designed for G4GLAM, a hair styling business in Lagos, Nigeria.

G4GLAM helps streamline salon operations by providing customers with a way to submit appointment enquiries while giving the business owner tools to manage hairstyles, availability and bookings.

## Overview

Managing customer enquiries and appointments manually can become difficult, especially when a stylist is busy attending to clients.

G4GLAM is being developed to simplify this process through a centralized platform for appointment enquiries, scheduling and salon administration.

## Features

### Customer-facing website
- Salon introduction and service presentation.
- Hairstyle and service information.
- Appointment enquiry submission.
- WhatsApp contact integration.

### Booking Management
- Customer booking enquiries.
- Appointment date preferences.
- Hairstyle selection.
- Booking status management.
- Availability management.
- Appointment time-slot generation based on hairstyle duration.

### Admin Dashboard
- Administrative login and session management.
- Manage hairstyle listings.
- Manage available appointment dates and times.
- View and manage booking enquiries.
- Monitor appointment statuses.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend development |
| FastAPI | REST API |
| SQLite | Database management |
| HTML5 | Web structure |
| CSS3 | Styling and layout |
| JavaScript | Frontend interactions |
| Git & GitHub | Version control |

## Project Structure

```text
G4GLAM/
│
├── backend/
│   ├── main.py
│   └── g4glam.db
│
├── frontend/
│   ├── index.html
│   ├── style.css
│   ├── script.js
│   ├── admin.html
│   ├── admin.css
│   ├── admin.js
│   ├── dashboard.html
│   ├── dashboard.css
│   └── dashboard.js
│
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.10 or later
- Git
- A modern web browser

### Installation

1. Clone the repository:

```bash
git clone https://github.com/Oyiwodu1/G4glam.git
```

2. Navigate into the project:

```bash
cd G4glam
```

3. Create a virtual environment:

```bash
python -m venv .venv
```

4. Activate the virtual environment.

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

5. Install the project dependencies using the backend requirements file, if present:

```bash
pip install -r backend/requirements.txt
```

6. Start the FastAPI application:

```bash
uvicorn backend.main:app --reload
```

7. Open the API documentation:

```text
http://127.0.0.1:8000/docs
```

**Note:** Frontend serving and dependency installation instructions should be adjusted to match the final repository configuration.

## Project Goals

G4GLAM aims to provide a practical digital solution for salon operations, improve appointment management and create a smoother customer booking experience.

## Future Improvements

- Automated WhatsApp customer responses.
- AI-powered customer assistance.
- Online appointment confirmations.
- Improved booking notifications.
- Production deployment.

## Developer

**Owoicho Faith Oyiwodu**

Computer Science | Python Developer | Aspiring AI Engineer

GitHub: [@Oyiwodu1](https://github.com/Oyiwodu1)

---

<p align="center">
  **G4GLAM — We Style You Smile.**
</p>

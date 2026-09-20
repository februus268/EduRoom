# EduRoom

> A Django-based school classroom and teaching schedule management system for managing rooms, bookings, availability, notifications, reports, and audit logs.

**Repository:** https://github.com/februus268/EduRoom

---

## Overview

EduRoom is a web application designed to simplify classroom and teaching-room management in a high-school environment.

The system provides role-based workflows for **teachers, academic-office staff, and administrators**, covering the full room-booking lifecycle from checking availability and creating bookings to approval, cancellation, reporting, and audit tracking.

The project is built with **Django 6.1** and uses SQLite for local development.

---

## Features

### Authentication & Role-Based Access

- Django authentication with login/logout.
- Three application roles:
  - **Teacher** (`teacher`)
  - **Academic Office** (`academic_office`)
  - **Administrator** (`admin`)
- Role-based access to dashboards and management functions.
- Automatic user profile creation through Django signals.

### Room Management

- Create and manage classrooms.
- Room information includes:
  - Room name
  - Building
  - Floor
  - Capacity
  - Equipment
  - Description
  - Availability status
- Room states:
  - Available
  - Maintenance
  - Disabled
- Rooms under maintenance or disabled cannot be booked.

### Room Booking

- Book a room by date and teaching period.
- Support for:
  - Subject
  - Class
  - Student count
  - Notes
  - Required equipment
- Validate:
  - Teaching period
  - Student count
  - Room capacity
  - Room availability
- Prevent double-booking of the same room, date, and period.
- Support for `confirmed`, `pending`, `reserved`, and `cancelled` booking states.

### Quick Booking

- Quickly find available rooms based on booking requirements.
- Consider room capacity and requested equipment.
- Useful for teachers who need to find a suitable room without manually checking every room.

### Weekly Calendar

- Weekly schedule overview.
- View room and teaching schedules by day and period.
- Configurable semester start date.
- Configurable number of periods per day and per session.

### Booking Cancellation

- Uses **soft cancellation** rather than immediately deleting booking history.
- Cancelled slots become available for future bookings.
- Historical booking information can remain available for reporting and auditing.

### Notifications

In-app notifications for events such as:

- Successful booking
- Booking approval
- Booking cancellation
- Room maintenance
- Upcoming teaching schedules

### Reports

#### Excel

Generate `.xlsx` reports using **OpenPyXL**.

#### PDF

Generate PDF reports using **ReportLab**, including Unicode font support for Vietnamese text.

#### Printable HTML

Provide a browser-friendly report view for printing.

### Audit Logs

Track important system actions with:

- User
- Action
- Details
- IP address
- Timestamp

This provides an activity history for administrative review and debugging.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.10+ / Django 6.1 |
| Database | SQLite for local development |
| Frontend | HTML5, CSS, Tailwind CSS, Alpine.js |
| Authentication | Django Authentication |
| Excel Export | OpenPyXL |
| PDF Export | ReportLab |
| Static Files | WhiteNoise |
| Production Server | Gunicorn |
| Configuration | Environment variables |

---

## Project Structure

```text
EduRoom/
├── booking/
│   ├── management/
│   │   └── commands/
│   │       └── seed_data.py
│   ├── migrations/
│   ├── admin.py
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
│
├── templates/
│   ├── booking/
│   │   ├── admin_dashboard.html
│   │   ├── audit_logs.html
│   │   ├── booking_page.html
│   │   ├── dashboard.html
│   │   ├── my_bookings.html
│   │   ├── notifications.html
│   │   ├── quick_booking.html
│   │   ├── report_print.html
│   │   ├── rooms_directory.html
│   │   └── weekly_calendar.html
│   └── registration/
│       └── login.html
│
├── thpt_booking/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── .env.example
├── .gitignore
├── manage.py
├── requirements.txt
└── README.md
```

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/februus268/EduRoom.git
cd EduRoom
```

### 2. Create a virtual environment

#### Windows

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, you can use:

```powershell
.venv\Scripts\activate.bat
```

#### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create `.env` from `.env.example`.

#### Windows PowerShell

```powershell
Copy-Item .env.example .env
```

#### macOS / Linux

```bash
cp .env.example .env
```

Edit `.env` and configure the values for your environment.

> **Important:** Never commit `.env` to a public repository.

### 5. Apply migrations

```bash
python manage.py migrate
```

### 6. Create sample data

EduRoom includes a development seed command:

```bash
python manage.py seed_data
```

The command creates sample users, rooms, bookings, notifications, and audit logs.

> The seed command is intended for local development and testing only. Do not use the demo credentials in production.

### 7. Run the development server

```bash
python manage.py runserver
```

Open:

```text
http://127.0.0.1:8000/
```

---

## Demo Accounts

The seed command creates local development accounts.

| Role | Username | Default Password |
|---|---|---|
| Administrator | `admin` | `admin123` |
| Academic Office | `giaovu` | `giaovu123` |
| Teacher | `nguyenvanhoang` | `gv123456` |
| Teacher | `lethitrang` | `gv123456` |
| Teacher | `tranthimai` | `gv123456` |

Passwords can be overridden through the corresponding environment variables:

```env
SEED_ADMIN_PASSWORD=
SEED_GIAOVU_PASSWORD=
SEED_TEACHER_PASSWORD=
```

> These credentials are for local demo/testing purposes only.

---

## Environment Variables

The project supports environment-based configuration.

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Django secret key |
| `DJANGO_DEBUG` | Enable/disable debug mode |
| `DJANGO_ALLOWED_HOSTS` | Allowed hosts for deployment |
| `CSRF_TRUSTED_ORIGINS` | Trusted origins for HTTPS/custom domains |
| `SEMESTER_START_DATE` | Start date used to calculate academic weeks |
| `PERIODS_PER_DAY` | Number of teaching periods per day |
| `PERIODS_PER_SESSION` | Number of periods in each session |
| `SEED_ADMIN_PASSWORD` | Local seed password for admin |
| `SEED_GIAOVU_PASSWORD` | Local seed password for academic office |
| `SEED_TEACHER_PASSWORD` | Local seed password for teachers |

Example:

```env
DJANGO_SECRET_KEY=your-secure-secret-key
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,[::1]

CSRF_TRUSTED_ORIGINS=http://localhost:8000

SEMESTER_START_DATE=2025-09-08
PERIODS_PER_DAY=10
PERIODS_PER_SESSION=5
```

---

## Database

EduRoom uses **SQLite** for local development.

The local database file is:

```text
db.sqlite3
```

It is intentionally excluded from Git through `.gitignore`.

To create a fresh database:

```bash
python manage.py migrate
python manage.py seed_data
```

The database schema is defined by Django models and migrations.

Main models include:

- `Room`
- `Booking`
- `Notification`
- `AuditLog`
- `UserProfile`

---

## Booking Logic

A booking is identified by:

```text
Room + Date + Period
```

Active bookings cannot occupy the same room and time slot.

Cancelled bookings do not block the slot, allowing the room to be booked again.

The system also validates:

- Period range
- Student count
- Room capacity
- Room status
- Booking conflicts

---

## Testing

Run the automated test suite:

```bash
python manage.py test
```

The test suite covers areas including:

- Authentication and dashboard access
- Booking creation
- Booking validation
- Pending booking conflicts
- Soft cancellation and re-booking
- Quick booking
- Weekly calendar
- Room management and maintenance
- Role-based permissions
- Admin dashboard and report export
- Semester configuration

Before deployment, also run:

```bash
python manage.py check
```

---

## Production Considerations

For deployment, configure at minimum:

```env
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=<secure-random-secret>
DJANGO_ALLOWED_HOSTS=<your-domain>
CSRF_TRUSTED_ORIGINS=https://<your-domain>
```

Collect static files:

```bash
python manage.py collectstatic
```

The project includes **WhiteNoise** for serving static assets and **Gunicorn** as a production WSGI server.

The current repository uses SQLite for local development. A production deployment with multiple users should evaluate an appropriate production database such as PostgreSQL and configure Django's `DATABASES` setting accordingly.

---

## Security Notes

- `.env` is excluded from version control.
- Local SQLite database files are excluded from version control.
- Demo credentials are intended only for local development.
- Production deployments should use a unique secret key.
- `DEBUG` should be disabled in production.
- `ALLOWED_HOSTS` should contain only trusted domains.
- `CSRF_TRUSTED_ORIGINS` should be configured for the deployed HTTPS domain.

---

## Development Workflow

Typical development workflow:

```bash
# Pull latest changes
git pull

# Activate environment
.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Apply migrations
python manage.py migrate

# Run tests
python manage.py test

# Start development server
python manage.py runserver
```

After making changes:

```bash
git status
git add .
git commit -m "Describe your changes"
git push
```

---

## Project Goals

EduRoom was built to explore practical software development concepts including:

- Django MVC/MVT architecture
- Relational data modeling
- CRUD operations
- Authentication and role-based authorization
- Server-side validation
- Database constraints
- Booking conflict detection
- File generation
- Audit logging
- Automated testing
- Environment-based configuration
- Git and GitHub workflow
- Production deployment preparation

---

## Future Improvements

Possible future improvements include:

- PostgreSQL production configuration
- Email notifications
- REST API for mobile/client applications
- More granular permission policies
- Advanced room recommendation
- Recurring bookings
- Calendar integration
- Improved analytics and usage statistics
- Automated deployment with CI/CD

---

## License

This project is currently intended as an educational and portfolio project.

If you plan to reuse or distribute the project, add an appropriate open-source license to this repository.

---

## Author

**Ngô Võ Công Quyến**

Information Technology Student

GitHub: https://github.com/februus268

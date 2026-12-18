# Shipping Management System

A web-based shipping management application built with **Python, Flask, MySQL, HTML, CSS, and JavaScript**. It provides customer-facing shipment creation and tracking, together with an administrator area for managing shipments and users.

## Features

- User registration and login with hashed passwords
- Customer dashboard to view shipments associated with the signed-in user
- Create a shipment and generate a unique tracking number
- Track a shipment using its tracking number
- View shipment tracking history
- Admin dashboard with shipment and user summaries
- Admin shipment status updates and tracking-history entries
- Admin user management
- JSON tracking endpoint

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python, Flask |
| Database | MySQL |
| Database integration | Flask-MySQLdb, PyMySQL |
| Frontend | HTML, CSS, JavaScript, Jinja templates |
| Password hashing | Werkzeug security utilities |

## Project structure

```text
Shipping-Management-System/
├── app.py
├── database.sql
├── requirements.txt
├── .env.example
├── .gitignore
├── static/
│   ├── script.js
│   └── style.css
└── templates/
    ├── admin_dashboard.html
    ├── admin_shipments.html
    ├── admin_users.html
    ├── base.html
    ├── create_shipment.html
    ├── index.html
    ├── login.html
    ├── register.html
    ├── track_shipment.html
    ├── update_shipment.html
    └── user_dashboard.html
```

## Prerequisites

- Python 3.9 or later
- MySQL Server (or XAMPP with MySQL)
- pip

## Setup and run

1. **Clone the repository**

   ```bash
   git clone https://github.com/YOUR-USERNAME/Shipping-Management-System.git
   cd Shipping-Management-System
   ```

2. **Create and activate a virtual environment**

   Windows:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```

   macOS / Linux:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Create the database**

   Start MySQL, then import `database.sql` using MySQL Workbench, phpMyAdmin, or the MySQL command line. For example:

   ```bash
   mysql -u root -p < database.sql
   ```

5. **Configure environment variables**

   Copy `.env.example` to `.env` and update the values for your MySQL installation. Set `FLASK_SECRET_KEY` to a long, random value. The application loads the `.env` file automatically using `python-dotenv`.

   PowerShell example:
   ```powershell
   $env:FLASK_SECRET_KEY="replace-with-a-long-random-secret"
   $env:MYSQL_HOST="localhost"
   $env:MYSQL_USER="root"
   $env:MYSQL_PASSWORD="your-mysql-password"
   $env:MYSQL_DB="shipping_management"
   ```

6. **Run the application**

   ```bash
   python app.py
   ```

   Open http://127.0.0.1:5000 in your browser.

## Create an administrator account

Register an account through the application first. Then, in your own local database, promote that account to administrator by using its email address:

```sql
USE shipping_management;
UPDATE users SET user_type = 'admin' WHERE email = 'your-email@example.com';
```

Sign out and sign in again to load the administrator dashboard. Do not publish real user information or passwords.

## Tracking API

The project includes this endpoint:

```http
GET /api/track/<tracking_number>
```

It returns a JSON response indicating whether the tracking number was found.

## Screenshots

Add your own application screenshots in a `screenshots/` folder and embed them here when ready. Do not add screenshots containing real personal data, credentials, or private shipment information.

## Security notes

- Keep `.env` out of Git; `.gitignore` excludes it.
- Use a strong, private `FLASK_SECRET_KEY` and a dedicated MySQL account for real deployments.
- The included app is an academic/demo project and has not been security-audited for production use.
- Use HTTPS, CSRF protection, input validation, and appropriate authorization/privacy controls before deploying publicly.

## Future improvements

- Email/SMS shipment notifications
- Shipment search, filtering, and pagination
- Automated tests and CI workflow
- Deployment configuration and production server setup

## Author

**Besta Charitha**  
B.Tech – Computer Science and Engineering  

---

If you find this project useful, feel free to star the repository.

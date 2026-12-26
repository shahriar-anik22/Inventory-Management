# Inventory Management System

A role-based inventory management application built with Python Flask, SQLite, HTML, CSS, and JavaScript.

## Overview

A centralized system for managing products, suppliers, stock levels, and inventory movements. It helps maintain accurate records, monitor stock availability, and simplify inventory operations.

## Features

- **Product Management** – Manage products, SKUs, categories, prices, and reorder levels.
- **Supplier Management** – Maintain supplier information and records.
- **Stock Management** – Track stock in, stock out, returns, and adjustments.
- **Dashboard** – Monitor total products, low-stock items, daily movements, and stock value.
- **Reports** – Filter inventory records and export reports as CSV.
- **Stock Protection** – Prevent negative inventory through transactional updates.
- **Archiving** – Preserve historical records without permanently deleting data.
- **Access Control** – Role-based permissions for different users.

## User Roles

| Features | Admin | Storekeeper | Viewer |
|---|:---:|:---:|:---:|
| Dashboard & Reports | ✓ | ✓ | ✓ |
| Products & Suppliers | ✓ | ✓ | |
| Stock Management | ✓ | ✓ | |
| User Management | ✓ | | |

## Technology Stack

- **Backend:** Python, Flask
- **Database:** SQLite
- **Frontend:** HTML5, CSS3, JavaScript

## Installation & Setup

**Requirements:** Python 3 and pip.

```bash
git clone https://github.com/<your-username>/<your-repository>.git
cd <your-repository>

python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

For Windows, activate the environment using:

```bash
venv\\Scripts\\activate
```

Open `http://127.0.0.1:5000` in your browser.

The database is initialized automatically on first run.

## Demo Accounts

| Username | Password | Role |
|---|---|---|
| `admin` | `admin123` | Admin |
| `store` | `store123` | Storekeeper |
| `viewer` | `viewer123` | Viewer |

*Demo credentials are intended for local testing only.*

## Project Structure

```text
Inventory-Management-System/
│
├── app.py
├── requirements.txt
│
├── templates/
│   └── app.html
│
└── static/
    ├── style.css
    └── script.js
```

## Database Structure

| Table | Description |
|---|---|
| `users` | User accounts, passwords, and roles |
| `products` | Product details and stock information |
| `suppliers` | Supplier records |
| `movements` | Inventory movement history |

## Security

- Password hashing using Werkzeug
- CSRF protection for form submissions
- Parameterized SQL queries
- Server-side access control
- CSV formula injection protection

For deployment, configure a persistent `SECRET_KEY` and use a production WSGI server with HTTPS.

## Future Improvements

- Purchase order management
- REST API integration
- Automated database backups
- Barcode and QR code scanning
- Multi-warehouse inventory management
- FIFO/LIFO stock valuation

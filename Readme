
# 🛫 AirBooking Backend (Django REST Framework)


## 🧭 Project Overview

The AirBooking backend is powered by **Django + Django REST Framework**. It handles authentication, booking logic, payment integration (Stripe), and admin management.

### ✨ Features
- RESTful API for frontend integration
- User authentication (JWT)
- Flight search and booking endpoints
- Stripe payment API (Test Mode)
- Admin dashboard for managing users & flights
- CORS & secure deployment configuration

---

## ⚙️ Setup Instructions (Backend)

### 1️⃣ Clone the Repository
```bash
git clone https://github.com/yourusername/airbooking-backend.git
cd airbooking-backend
```

### 2️⃣ Create Virtual Environment
```bash
python -m venv venv
venv\Scripts\activate   # On Windows
source venv/bin/activate  # On Mac/Linux
```

### 3️⃣ Install Dependencies
```bash
pip install -r requirements.txt
```

### 4️⃣ Apply Migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### 5️⃣ Create Superuser (optional)
```bash
python manage.py createsuperuser
```

### 6️⃣ Run the Development Server
```bash
python manage.py runserver
```

---

## 🧩 API Documentation

| Endpoint | Method | Description |
|-----------|---------|-------------|
| `/api/flights/` | GET | Get list of flights |
| `/api/book/` | POST | Book a flight |
| `/api/my-trips/` | GET | Get user bookings |
| `/api/create-payment/` | POST | Create Stripe payment intent |
| `/api/admin/` | GET | Django admin panel |

---

## 🔑 Environment Variables

In your `.env` file or Render environment, add:

```
STRIPE_PUBLIC_KEY=pk_test_51QNszREOpq520XH9eMo4zIn8a0qGkk8V9WceLvS5UDIyXNnei6V57ixBDh2xW59NpElQVVQSLmNsrP08FDtEhQz1002qjylZfb
STRIPE_SECRET_KEY=sk_test_51QNszREOpq520XH99D1ZDQw3DLCKChzUlACQsqpM4BUNkpt5h5bCxmokG2OjstnurmiiN5HnAlB8xLnilpeKcP1G00Yr5gDFDk
DEBUG=True
ALLOWED_HOSTS=*
```

---

## 🧑‍💻 Admin Credentials (Test Mode)

| Field | Value |
|--------|--------|
| **Username** | admin |
| **Password** | admin |

---

## 🖼️ Screenshot Preview

![Backend Screenshot](./screenshot/1.png)


---

## 🚀 Deployment Notes

- Backend deployed on **Render**
- Frontend communicates via `/api/` routes
- CORS enabled for React domain

---

## 📜 License
This project is licensed under the MIT License. For educational use only.

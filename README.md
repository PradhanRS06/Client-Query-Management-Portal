# Client Query Management System (Streamlit Demo)

A clean, readable demo that lets clients submit queries and support teams manage them. Comes with:
- ✅ Login/registration (username + password hashing)
- ✅ Client submission form
- ✅ Support dashboard (filter, search, close queries)
- ✅ Basic metrics (open/closed totals, avg resolution hours, top headings)
- ✅ Preloaded demo data from `data/synthetic_client_queries.csv`
- ✅ SQLite by default for zero setup

> **Note:** This demo uses SQLite to make it easy to run anywhere. If you need MySQL, the schema is compatible—swap the persistence layer as needed.

---

## Quickstart

```bash
# 1) Create a virtual env (recommended)
python -m venv .venv && . .venv/bin/activate  # Windows: .venv\Scripts\activate

# 2) Install dependencies
pip install -r requirements.txt

# 3) Run the app
streamlit run app.py
```

On first launch, the app initializes `app.db` and preloads demo rows from `data/synthetic_client_queries.csv`.

---

## Usage

### Register
- Choose **Register** in the sidebar, set username/password and role (**Client** or **Support**).

### Client
- Fill the form and submit a new query.
- See your recent queries in a table (searchable).

### Support
- Use **Manage** tab to filter/search and close a query by ID.
- **Metrics** tab shows totals, open vs closed, avg resolution time, and top headings.
- **Explore** tab lists everything.

---

## Data Model (SQLite)

**users**
- `username` TEXT (PK)
- `hashed_password` TEXT
- `role` TEXT in {Client, Support}

**queries**
- `query_id` INTEGER (PK, autoincrement)
- `mail_id` TEXT
- `mobile_number` TEXT
- `query_heading` TEXT
- `query_description` TEXT
- `status` TEXT in {Open, Closed} (default Open)
- `query_created_time` TEXT (ISO)
- `query_closed_time` TEXT (ISO or NULL)

---

## Switching to MySQL (optional)

This project keeps DB logic in `db.py`. For a MySQL setup, you can:
1. Create the same tables in MySQL.
2. Replace the `sqlite3` code with `mysql-connector-python` or `pymysql` connections.
3. Update environment variables and connection params accordingly.

The rest of the app (Streamlit UI) remains the same.

---

## Files

- `app.py` — Streamlit UI
- `db.py` — Simple SQLite data layer
- `utils.py` — Password hashing helper
- `init_db.py` — Optional seeding script
- `requirements.txt` — Dependencies
- `data/synthetic_client_queries.csv` — Demo data

---

## Notes

- Passwords are hashed using SHA-256 for demo purposes (consider stronger schemes like bcrypt/argon2 in production).
- The app keeps things intentionally simple and readable.

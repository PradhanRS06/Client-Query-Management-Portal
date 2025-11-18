# ---------------------------------------------------------
# DATABASE INITIALIZER SCRIPT
# ---------------------------------------------------------

import db

# ---------------------------------------------------------
# MAIN EXECUTION (RUN ONCE TO LOAD DEMO DATA)
# ---------------------------------------------------------

if __name__ == "__main__":
    db.init_db(load_demo_csv="data/synthetic_client_queries.csv")
    print("Database initialized and demo data loaded into app.db")

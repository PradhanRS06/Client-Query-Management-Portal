import streamlit as st
import pandas as pd
from utils import hash_password
import db

# PAGE CONFIG

st.set_page_config(page_title="Client Query Management System", page_icon="🧭", layout="wide")

# INITIALIZE DB SAFELY

if "bootstrapped" not in st.session_state:
    # Safe: this will NOT reload CSV if there are already rows in the DB
    db.init_db(load_demo_csv="data/synthetic_client_queries.csv")
    st.session_state.bootstrapped = True

# TITLE

st.title("🧭 Client Query Management System")

# SLIDER LOGIN/REGISTER

with st.sidebar:
    st.header("Login / Register")
    mode = st.radio("Choose mode", ["Login","Register"], horizontal=True)
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    role = st.selectbox("Role", ["Client","Support"], index=0)
    if mode == "Register":
        if st.button("Create account"):
            ok = db.create_user(username, hash_password(password), role)
            st.success("Account created. Please login.") if ok else st.error("Username exists or invalid input.")
    else:
        if st.button("Login"):
            auth = db.authenticate(username, hash_password(password))
            if auth:
                st.session_state.user = {"username": auth[0], "role": auth[1]}
                st.success(f"Logged in as {auth[0]} ({auth[1]})")
            else:
                st.error("Invalid credentials.")

# REQUIRED LOGIN

user = st.session_state.get("user")
if not user:
    st.info("Please login from the sidebar to continue.")
    st.stop()

st.success(f"Welcome, **{user['username']}** · Role: **{user['role']}**")

#------------------------------------------------------------------------
### CLIENT PAGE
#------------------------------------------------------------------------

if user["role"] == "Client":
    st.subheader("Submit a new query")
    with st.form("client_form"):
        mail = st.text_input("Email ID")
        mobile = st.text_input("Mobile Number")
        heading = st.text_input("Query Heading")
        desc = st.text_area("Query Description")
        submitted = st.form_submit_button("Submit")
        if submitted:
            if not heading.strip():
                st.warning("Heading is required.")
            else:
                qid = db.insert_query(mail, mobile, heading, desc)
                st.success(f"Query submitted with ID: {qid}")

    st.divider()
    st.subheader("My recent queries")
    search = st.text_input("Search", key="clisearch")
    rows = db.list_queries(search=search)
    df = pd.DataFrame(rows)
    if not df.empty:
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No queries yet.")

#------------------------------------------------------------------------
### SUPPORT PAGE
#------------------------------------------------------------------------

else:
    tab1, tab2, tab3 = st.tabs(["📋 Manage", "📈 Metrics", "🔍 Explore"])

# MANAGER TAB

    with tab1:
        c1, c2 = st.columns(2)
        with c1:
            status = st.selectbox("Filter by status", ["All","Open","Closed"])
        with c2:
            search = st.text_input("Search text")
        stat = None if status=="All" else status
        rows = db.list_queries(status=stat, search=search)
        df = pd.DataFrame(rows)
        
        if not df.empty:
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("No matching queries.")

        if not df.empty:
            qid = st.number_input("Enter Query ID to close", min_value=0, step=1, value=0)
            if st.button("Close selected Query"):
                if qid and int(qid) in set(df["query_id"].astype(int)):
                    if db.close_query(int(qid)):
                        st.success(f"Closed query {int(qid)}")
                        st.experimental_rerun()
                else:
                    st.warning("Enter a valid Query ID visible in the table above.")

# METRIX TAB

    with tab2:
        st.write("Overall metrics")
        m = db.metrics()
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("Total", m["total"])
        c2.metric("Open", m["open"])
        c3.metric("Closed", m["closed"])
        c4.metric("Avg Resolution (hrs)", round(m["avg_resolution_hours"],2) if m["avg_resolution_hours"] else "—")
        st.write("Top query headings")
        st.table(pd.DataFrame(m["top_query_headings"], columns=["Query Heading","Count"]))

# EXPLORE TAB

    with tab3:
        st.write("Explore all queries")
        df_all = pd.DataFrame(db.list_queries())
        if not df_all.empty:
            st.dataframe(df_all, use_container_width=True, hide_index=True)
        else:
            st.info("No data.")


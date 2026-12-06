
import streamlit as st
from database import connect_db
from database_reset import reset_database, hydration_files

st.set_page_config(
    page_title="Database Application",
    page_icon="🗄️",
    layout="wide"
)

st.title("Database Application")

st.write("Welcome to our database management application.")

st.divider()

st.header("Home")

st.write("""
This application allows users to interact with our database
without needing to access the database directly.

Use the navigation menu on the left to:
- Enter new information
- Search existing records
- Run database queries
""")

st.subheader("Application Status")

col1, col2 = st.columns(2)

with col1:
    st.info("Database: Not Connected")

with col2:
    st.success("Application: Running")

st.subheader("Database Connection")

if st.button("Test Database Connection"):

    try:
        connection = connect_db()

        if connection.is_connected():
            st.success("Successfully connected to MySQL!")

        connection.close()

    except Exception as e:
        st.error(f"Database connection failed: {e}")

st.divider()
st.subheader("Reset Database")
st.warning("Reset Data replaces the current test records in dbprog. Stop other users and check your configured server before continuing. A local backup is created first.")
try:
    files = hydration_files()
    st.caption(f"{len(files)} CSV files found in DataHydration. Schema and dependencies are retrieved from MySQL when you run an operation.")
    missing = False
except ValueError as exc:
    st.error(str(exc))
    missing = True

if st.button("Validate Hydration Files", disabled=missing):
    try:
        with st.spinner("Checking CSVs against live table metadata..."):
            counts, _ = reset_database(mode="validate")
        st.success("CSV headers and supported data types passed validation. MySQL constraints are checked during the actual reset.")
        st.table([{"Table": t, "CSV rows": n} for t, n in counts.items()])
    except Exception as exc:
        st.error(str(exc))

confirmed = st.checkbox("I understand that this replaces all current records in the selected dbprog test tables.", key="confirm_db_reset")
reset_data = st.button("Reset Data", disabled=missing or not confirmed)
st.caption("Delete and reload records in a single transaction, preserving the live schema.")
if reset_data:
    try:
        with st.spinner("Restoring baseline test data..."):
            counts, backup_path = reset_database(mode="data")
        st.success(f"Data reset successfully. Restored {sum(counts.values())} records.")
        st.info(f"Pre-reset backup: {backup_path}")
        st.table([{"Table": table, "Rows restored": count} for table, count in counts.items()])
    except Exception as exc:
        st.error(str(exc))

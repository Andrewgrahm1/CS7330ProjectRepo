import streamlit as st
from database import connect_db
from database_reset import reset_database, hydration_files


def render_home():
    st.set_page_config(
        page_title="Database Application",
        layout="wide"
    )

    st.title("CS 7330 Tournament Database Application Project")

    st.write("GROUP 11: Andrew Graham, Arati Kakde, Emmanuel Layade, Sebastian Hahsler")

    st.divider()

    if "db_status" not in st.session_state:
        st.session_state.db_status = "not_tested"

    if "db_error" not in st.session_state:
        st.session_state.db_error = ""


    def test_database_connection():
        st.session_state.db_error = ""

        try:
            connection = connect_db()

            try:
                if connection.is_connected():
                    st.session_state.db_status = "connected"
                else:
                    st.session_state.db_status = "failed"
                    st.session_state.db_error = "Connection is not active."
            finally:
                connection.close()

        except Exception as e:
            st.session_state.db_status = "failed"
            st.session_state.db_error = str(e)


    st.subheader("Application Status")

    col1, col2 = st.columns(2)

    with col1:
        if st.session_state.db_status == "connected":
            st.success("Database: Connected")

        elif st.session_state.db_status == "failed":
            st.error("Database: Connection Failed")

        else:
            st.info("Database: Not Tested")

    with col2:
        st.success("Application: Running")


    st.subheader("Database Connection")

    st.button(
        "Test Database Connection",
        on_click=test_database_connection
    )

    if st.session_state.db_status == "connected":
        st.success("Successfully connected to MySQL!")

    elif st.session_state.db_status == "failed":
        st.error(
            f"Database connection failed: "
            f"{st.session_state.db_error}"
        )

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


st.navigation([
    st.Page(render_home, title="Home", default=True),
    st.Page("pages/9_Bulk_Load.py", title="Bulk Load"),
    st.Page("pages/Match.py", title="Match"),
    st.Page("pages/Player.py", title="Player"),
    st.Page("pages/Queries.py", title="Queries"),
    st.Page("pages/Ratings.py", title="Ratings"),
    st.Page("pages/Tournament.py", title="Tournament"),
]).run()

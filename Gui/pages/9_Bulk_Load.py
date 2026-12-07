import streamlit as st
from bulk_load import TABLES, bulk_load

st.title("Bulk Load Data")
st.write("Upload an Excel or CSV file to a table in dbprog.")
st.caption("THIS IS ONLY FOR TESTING PURPOSES.")

with st.form("bulk_load_form"):
    table_name = st.selectbox("Select target table", TABLES)
    uploaded_file = st.file_uploader("Upload Excel or CSV file", type=["xlsx", "csv"])
    submitted = st.form_submit_button("Bulk Load")

if submitted:
    if uploaded_file is None:
        st.warning("Please upload a file first.")
    else:
        try:
            with st.spinner("Validating and inserting records..."):
                inserted = bulk_load(table_name, uploaded_file)
            st.success(f"Successfully inserted {inserted} records into dbprog.{table_name}.")
        except Exception as error:
            st.error(f"Bulk load failed: {error}")

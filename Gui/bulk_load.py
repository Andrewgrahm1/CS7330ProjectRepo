import csv
import io
from datetime import datetime
from openpyxl import load_workbook
from database import connect_db
from functions.helper_functions import normalize_state

DATABASE = "dbprog"
TABLES = (
    "Player", "Registered", "MatchType", "Tournament", "Directors",
    "TMatch", "CurrentRating", "RatingHistory"
)

def read_file(uploaded_file):
    uploaded_file.seek(0)
    if uploaded_file.name.lower().endswith(".xlsx"):
        workbook = load_workbook(uploaded_file, read_only=True, data_only=True)
        try:
            records = list(workbook.worksheets[0].values)
        finally:
            workbook.close()
    elif uploaded_file.name.lower().endswith(".csv"):
        records = list(csv.reader(io.StringIO(
            uploaded_file.read().decode("utf-8-sig"), newline=""
        )))
    else:
        raise ValueError("Upload an .xlsx or .csv file.")

    if not records:
        raise ValueError("The file is empty.")

    headers = [str(value).strip() if value is not None else ""
               for value in records[0]]
    if not all(headers) or len(set(headers)) != len(headers):
        raise ValueError("Column headers must be nonempty and unique.")

    rows = []
    for row_number, row in enumerate(records[1:], start=2):
        if all(value is None or value == "" for value in row):
            continue
        if len(row) != len(headers):
            raise ValueError(f"Row {row_number} does not match the header length.")
        rows.append(tuple(None if value == "" else value for value in row))

    if not rows:
        raise ValueError("The file contains no data rows.")
    return headers, rows

def quote_identifier(name):
    return "`" + name.replace("`", "``") + "`"

def bulk_load(table_name, uploaded_file):
    if table_name not in TABLES:
        raise ValueError("Select a supported project table.")

    connection = connect_db()
    cursor = None
    try:
        connection.autocommit = False
        cursor = connection.cursor()
        cursor.execute("""
            SELECT TABLE_NAME
            FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
              AND TABLE_TYPE = 'BASE TABLE'
        """, (DATABASE, table_name))
        if cursor.fetchone() is None:
            raise ValueError(f"Table {DATABASE}.{table_name} does not exist.")
        
        cursor.execute("""
            SELECT COLUMN_NAME, DATA_TYPE
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
            ORDER BY ORDINAL_POSITION
        """, (DATABASE, table_name))
        schema = dict(cursor.fetchall())
        headers, rows = read_file(uploaded_file)
        missing = sorted(set(schema) - set(headers))
        unexpected = sorted(set(headers) - set(schema))
        if missing or unexpected:
            raise ValueError(
                f"File columns do not match {DATABASE}.{table_name}. "
                f"Missing columns: {', '.join(missing) or 'None'}. "
                f"Unexpected columns: {', '.join(unexpected) or 'None'}."
            )

        state_columns = {
            "Registered": {"State"},
            "Tournament": {"State", "StateRestriction"},
        }.get(table_name, set())
        converted_rows = []
        for row in rows:
            values = []
            for column, value in zip(headers, row):
                data_type = schema[column].lower()
                if value is not None:
                    if data_type == "bit":
                        if value not in (0, 1, "0", "1"):
                            raise ValueError(f"{column} must contain 0 or 1.")
                        value = int(value)
                    elif data_type == "date" and isinstance(value, datetime):
                        value = value.date()
                    elif data_type in ("varchar", "char", "text"):
                        value = str(value)
                if column in state_columns:
                    if column == "StateRestriction" and isinstance(value, str) and value.strip().upper() == "NULL":
                        value = None
                    value = normalize_state(value)
                values.append(value)
            converted_rows.append(tuple(values))
        columns = ", ".join(quote_identifier(c) for c in headers)
        placeholders = ", ".join(["%s"] * len(headers))
        query = (
            f"INSERT INTO {quote_identifier(DATABASE)}."
            f"{quote_identifier(table_name)} ({columns}) "
            f"VALUES ({placeholders})"
        )
        cursor.executemany(query, converted_rows)
        inserted = cursor.rowcount
        connection.commit()
        return inserted
    except Exception:
        connection.rollback()
        raise
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            connection.close()

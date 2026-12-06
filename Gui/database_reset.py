"""Reset the dbprog test data using live MySQL metadata, not a static SQL file."""
import csv
import math
from datetime import date, datetime, timezone
from decimal import Decimal
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from tempfile import mkdtemp

DATABASE = "dbprog"
DATA_DIR = Path(__file__).resolve().parent.parent / "DataHydration"
# Guard against accidentally resetting only part of the known project snapshot.
TABLES = ("Player", "MatchType", "Registered", "Tournament", "Directors",
          "CurrentRating", "TMatch", "RatingHistory")
LOCK_NAME = "dbprog.project_reset"


def quote(name):
    return "`" + name.replace("`", "``") + "`"


def qualified(table):
    return f"{quote(DATABASE)}.{quote(table)}"


def hydration_files(data_dir=DATA_DIR):
    folder = Path(data_dir)
    if not folder.is_dir():
        raise ValueError(f"Missing directory: {folder}")
    files = {p.stem: p for p in folder.glob("*.csv") if p.is_file()}
    missing = set(TABLES) - files.keys()
    if missing:
        raise ValueError("Missing CSV files: " + ", ".join(t + ".csv" for t in sorted(missing)))
    return files


def dependency_order(tables, relationships):
    """relationships: (child schema, child table, parent schema, parent table)."""
    scope = set(tables)
    parents = {t: set() for t in sorted(scope)}
    for child_schema, child, parent_schema, parent in relationships:
        child_in = child_schema == DATABASE and child in scope
        parent_in = parent_schema == DATABASE and parent in scope
        if child_in != parent_in:
            raise ValueError(f"Foreign key crosses reset scope: {child_schema}.{child} -> {parent_schema}.{parent}. Reset stopped.")
        if child_in and parent_in:
            parents[child].add(parent)
    try:
        return tuple(TopologicalSorter({t: sorted(p) for t, p in parents.items()}).static_order())
    except CycleError as exc:
        raise ValueError("Cyclic/self-referencing foreign keys are not supported by this reset.") from exc


def discover_schema(cursor, files):
    cursor.execute("""
        SELECT TABLE_NAME, ENGINE FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = %s AND TABLE_TYPE = 'BASE TABLE'
    """, (DATABASE,))
    live = dict(cursor.fetchall())
    missing = set(files) - live.keys()
    if missing:
        raise ValueError("Missing live tables (cannot discover their schema): " + ", ".join(sorted(missing)) + ". Restore their schema from a backup first.")
    for table in files:
        if (live[table] or "").lower() != "innodb":
            raise ValueError(f"{table}: reset requires InnoDB for transactional restoration.")
    cursor.execute("""
        SELECT DISTINCT TABLE_SCHEMA, TABLE_NAME,
               REFERENCED_TABLE_SCHEMA, REFERENCED_TABLE_NAME
        FROM information_schema.KEY_COLUMN_USAGE
        WHERE REFERENCED_TABLE_NAME IS NOT NULL
          AND (TABLE_SCHEMA = %s OR REFERENCED_TABLE_SCHEMA = %s)
    """, (DATABASE, DATABASE))
    order = dependency_order(files, cursor.fetchall())
    # Refuse triggers to avoid unintended side effects during DELETE/INSERT.
    cursor.execute("""
        SELECT EVENT_OBJECT_TABLE, TRIGGER_NAME FROM information_schema.TRIGGERS
        WHERE TRIGGER_SCHEMA = %s
    """, (DATABASE,))
    triggers = [(t, n) for t, n in cursor.fetchall() if t in files]
    if triggers:
        raise ValueError(f"Reset does not support tables with triggers: {triggers}")
    definitions, columns = {}, {}
    for table in order:
        cursor.execute(f"SHOW CREATE TABLE {qualified(table)}")
        definitions[table] = cursor.fetchone()[1]
        cursor.execute("""
            SELECT COLUMN_NAME, DATA_TYPE, COLUMN_TYPE, IS_NULLABLE,
                   CHARACTER_MAXIMUM_LENGTH, CHARACTER_SET_NAME, EXTRA
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
            ORDER BY ORDINAL_POSITION
        """, (DATABASE, table))
        specs = {}
        for name, dtype, fulltype, nullable, length, charset, extra in cursor.fetchall():
            if "VIRTUAL GENERATED" in extra.upper() or "STORED GENERATED" in extra.upper():
                raise ValueError(f"{table}.{name}: generated columns are not supported by this CSV reset.")
            specs[name] = (dtype.lower(), fulltype.lower(), nullable == "YES", length, charset)
        if not specs:
            raise ValueError(f"Cannot read column metadata for {table}.")
        columns[table] = specs
    return order, definitions, columns


def convert(raw, spec):
    dtype, fulltype, nullable, length, charset = spec
    if raw == "" or raw.upper() == "NULL":
        if nullable:
            return None
        raise ValueError("blank/NULL value not allowed")
    if dtype in {"char", "varchar", "tinytext", "text", "mediumtext", "longtext", "enum", "set", "json"}:
        if length is not None and len(raw) > length:
            raise ValueError(f"value exceeds {length} characters")
        if charset in {"utf8mb3", "utf8"} and any(ord(c) > 0xffff for c in raw):
            raise ValueError("character not supported by utf8mb3")
        return raw  # IDs and years stored as VARCHAR retain leading zeroes.
    if dtype in {"tinyint", "smallint", "mediumint", "int", "integer", "bigint", "year"}:
        value = int(raw)
        if dtype == "year" and not 1901 <= value <= 2155 and value != 0:
            raise ValueError("invalid YEAR value")
        return value
    if dtype in {"float", "double", "real"}:
        value = float(raw)
        if not math.isfinite(value):
            raise ValueError("non-finite numeric value")
        return value
    if dtype in {"decimal", "numeric"}:
        value = Decimal(raw)
        if not value.is_finite():
            raise ValueError("non-finite decimal value")
        return value
    if dtype == "date":
        value = date.fromisoformat(raw)
        if value.isoformat() != raw or value.year < 1000:
            raise ValueError("expected YYYY-MM-DD")
        return value
    if dtype in {"datetime", "timestamp"}:
        return datetime.fromisoformat(raw)
    if dtype == "bit":
        token = raw.lower()
        if token.startswith("b'") and token.endswith("'"):
            value = int(token[2:-1], 2)
        elif token.startswith("0x"):
            value = int(token, 16)
        else:
            value = int(token)
        bits = int(fulltype.partition("(")[2].partition(")")[0] or "1")
        if not 0 <= value < 2**bits:
            raise ValueError(f"invalid BIT({bits}) value")
        return value
    raise ValueError(f"unsupported CSV column type {fulltype}")


def load_snapshot(files, columns):
    snapshot = {}
    for table, specs in columns.items():
        with files[table].open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f, strict=True)
            headers = reader.fieldnames or []
            missing, extra = set(specs) - set(headers), set(headers) - set(specs)
            if missing or extra or len(headers) != len(set(headers)):
                raise ValueError(f"{files[table].name}: missing columns {sorted(missing)}; unexpected columns {sorted(extra)}; headers must be unique.")
            rows = []
            for row in reader:
                if None in row or any(v is None for v in row.values()):
                    raise ValueError(f"{files[table].name} line {reader.line_num}: wrong number of fields")
                values = []
                for name, spec in specs.items():
                    try:
                        values.append(convert(row[name], spec))
                    except (ValueError, ArithmeticError) as exc:
                        raise ValueError(f"{files[table].name} line {reader.line_num}, {name}: {exc}") from exc
                rows.append(tuple(values))
            snapshot[table] = (tuple(specs), rows)
    return snapshot


def backup_database(cursor, order, definitions, backup_root=None):
    """Capture schema and CSV rows before deletion."""
    root = Path(backup_root or Path(__file__).resolve().parent.parent / "Backups")
    root.mkdir(parents=True, exist_ok=True)
    folder = Path(mkdtemp(prefix=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ_"), dir=root))
    (folder / "original_schema.sql").write_text(
        "USE `dbprog`;\n\n" + "\n\n".join(definitions[t].rstrip(";") + ";" for t in order) + "\n", encoding="utf-8")
    for table in order:
        cursor.execute(f"SELECT * FROM {qualified(table)}")
        headers = [c[0] for c in cursor.description]
        records = cursor.fetchall()
        with (folder / f"{table}.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(["NULL" if v is None else (int.from_bytes(v, "big") if isinstance(v, (bytes, bytearray)) else v) for v in r] for r in records)
    (folder / "BACKUP_COMPLETE.txt").write_text("Backup completed before reset. CSV uses the project's NULL convention.\n", encoding="utf-8")
    return folder


def insert_snapshot(cursor, order, snapshot):
    counts = {}
    for table in order:
        headers, rows = snapshot[table]
        cols = ", ".join(map(quote, headers))
        placeholders = ", ".join(["%s"] * len(headers))
        try:
            if rows:
                cursor.executemany(f"INSERT INTO {qualified(table)} ({cols}) VALUES ({placeholders})", rows)
            cursor.execute(f"SELECT COUNT(*) FROM {qualified(table)}")
            actual = cursor.fetchone()[0]
            if actual != len(rows):
                raise ValueError(f"expected {len(rows)} rows, found {actual}")
        except Exception as exc:
            raise RuntimeError(f"{table}.csv: {exc}") from exc
        counts[table] = actual
    return counts


def replace_rows(cursor, order, snapshot):
    for table in reversed(order):
        cursor.execute(f"DELETE FROM {qualified(table)}")
    return insert_snapshot(cursor, order, snapshot)


def reset_database(mode="data", data_dir=DATA_DIR, backup_root=None):
    """Replace rows transactionally or validate CSVs without changing data.

    Stop other writers and schema changes before resetting data.
    """
    if mode not in {"data", "validate"}:
        raise ValueError("Unknown reset mode; use data or validate")
    files = hydration_files(data_dir)
    from database import connect_db
    connection = connect_db()
    cursor = None
    locked = False
    backup_path = None
    stage = "checking connection"
    try:
        connection.autocommit = False
        cursor = connection.cursor()
        cursor.execute("SELECT DATABASE()")
        if cursor.fetchone()[0] != DATABASE:
            raise ValueError("Connection must select dbprog. Check your configuration.")
        cursor.execute("SELECT GET_LOCK(%s, 0)", (LOCK_NAME,))
        locked = cursor.fetchone()[0] == 1
        if not locked:
            raise RuntimeError("Another reset is running or the reset lock is unavailable.")
        cursor.execute("SET SESSION FOREIGN_KEY_CHECKS = 1")
        cursor.execute("SET SESSION UNIQUE_CHECKS = 1")
        cursor.execute("SET SESSION SQL_SAFE_UPDATES = 0")
        cursor.execute("SELECT @@SESSION.sql_mode")
        modes = (cursor.fetchone()[0] or "").split(",")
        modes = list(dict.fromkeys([m for m in modes if m] + ["STRICT_ALL_TABLES", "NO_AUTO_VALUE_ON_ZERO"]))
        cursor.execute("SET SESSION sql_mode = %s", (",".join(modes),))
        stage = "discovering live schema"
        order, definitions, columns = discover_schema(cursor, files)
        stage = "validating CSV headers and values"
        snapshot = load_snapshot(files, columns)
        connection.commit()
        if mode == "validate":
            return {t: len(snapshot[t][1]) for t in order}, None
        stage = "backing up live schema and records"
        connection.start_transaction(consistent_snapshot=True)
        backup_path = backup_database(cursor, order, definitions, backup_root)
        connection.commit()
        stage = "validating and replacing rows"
        connection.start_transaction()
        counts = replace_rows(cursor, order, snapshot)
        connection.commit()
        return counts, backup_path
    except Exception as exc:
        try:
            connection.rollback()
        except Exception:
            pass
        recovery = (f" Backup: {backup_path}." if backup_path else "")
        raise RuntimeError(f"Reset failed while {stage}: {exc}.{recovery}") from exc
    finally:
        try:
            if cursor is not None:
                try:
                    if locked:
                        cursor.execute("SELECT RELEASE_LOCK(%s)", (LOCK_NAME,))
                        cursor.fetchone()
                except Exception:
                    pass  # Closing the connection releases the lock too.
                finally:
                    cursor.close()
        finally:
            connection.close()

from database_reset import reset_database

if __name__ == "__main__":
    counts, _ = reset_database(mode="validate")
    for table, count in counts.items():
        print(f"{table}: {count} rows")
    print(f"Metadata/CSV validation passed: {sum(counts.values())} rows")
    print("Primary keys, foreign keys and CHECK constraints are tested by MySQL during reset.")


from database import connect_db
from functions.rating_database import rate_tournament

conn = connect_db()

try:
    tournament_id = int(input("Enter tournament ID to rate: "))

    confirmation = input(
        "This will update the database. Type RATE to continue: "
    )

    if confirmation == "RATE":
        preview = rate_tournament(conn, tournament_id)

        print("\n===== RATINGS SAVED =====")
        print("Tournament:", preview["tournament"]["TournamentName"])
        print("Matches processed:", len(preview["matches"]))

        print("\n===== FINAL RATINGS =====")

        for player_id, rating in sorted(
            preview["final_ratings"].items()
        ):
            print(player_id, ":", rating)

    else:
        print("Rating operation cancelled.")

finally:
    conn.close()

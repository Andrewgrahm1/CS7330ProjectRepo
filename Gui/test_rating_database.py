from functions.rating_database import get_rated_tournaments
from database import connect_db
from functions.rating_database import preview_tournament_ratings

from functions.rating_database import (
    get_tournament_matches,
    get_tournament_info
)


conn = connect_db()

try:
    tournament_id = int(input("Enter a tournament ID: "))

    tournament = get_tournament_info(conn, tournament_id)

    if tournament is None:
        print("Tournament not found.")

    else:
        print("\n===== TOURNAMENT INFORMATION =====")

        print("Name:", tournament["TournamentName"])
        print("Start date:", tournament["StartDate"])
        print("Match type:", tournament["TypeName"])
        print("Already rated:", tournament["RatingStatus"])

        matches = get_tournament_matches(conn, tournament_id)

        print("\n===== TOURNAMENT MATCHES =====")

        if not matches:
            print("No matches found.")

        for match in matches:
            print(f"\nMatch ID: {match['MatchID']}")
            print(f"Order: {match['MatchOrder']}")

            print(
                f"{match['HomePlayerName']} "
                f"({match['HomePlayerScore']}) vs "
                f"{match['RoadPlayerName']} "
                f"({match['RoadPlayerScore']})"
            )

        print("\n===== RATED TOURNAMENTS =====")

        tournaments = get_rated_tournaments(
            conn,
            tournament["MatchTypeID"],
            tournament_id
        )

        for item in tournaments:
            selected = " <-- SELECTED" if item["TournamentID"] == tournament_id else ""

            print(
                item["TournamentName"],
                "|",
                item["StartDate"],
                "| ID:",
                item["TournamentID"],
                selected
            )
        
        print("\n===== RATING PREVIEW =====")

        preview = preview_tournament_ratings(conn, tournament_id)

        for match in preview["matches"]:
            print("\nTournament:", match["TournamentName"])
            print("Match ID:", match["MatchID"])
            print("Order:", match["MatchOrder"])

            print(
                match["HomePlayerName"],
                "| Before:", match["HomeRatingBefore"],
                "| After:", match["HomeRatingAfter"]
            )

            print(
                match["RoadPlayerName"],
                "| Before:", match["RoadRatingBefore"],
                "| After:", match["RoadRatingAfter"]
            )

        print("\n===== FINAL RATINGS =====")

        for player_id, rating in sorted(preview["final_ratings"].items()):
            print(player_id, ":", rating)


finally:
    conn.close()


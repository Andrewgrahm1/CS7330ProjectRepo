from functions.rating_functions import process_matches


def get_tournament_matches(conn, tournament_id):
    
    """
    Retrieve all matches for a tournament,
    including player names and match results.
    """

    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                m.MatchID,
                m.TournamentID,
                m.MatchOrder,
                m.MatchDate,
                m.HomePlayer,
                m.RoadPlayer,
                m.HomePlayerScore,
                m.RoadPlayerScore,

                CONCAT(home.FirstName, ' ', home.LastName)
                    AS HomePlayerName,

                CONCAT(road.FirstName, ' ', road.LastName)
                    AS RoadPlayerName

            FROM TMatch m

            JOIN Player home
                ON m.HomePlayer = home.ID

            JOIN Player road
                ON m.RoadPlayer = road.ID

            WHERE m.TournamentID = %s

            ORDER BY m.MatchOrder
        """, (tournament_id,))

        return cursor.fetchall()

    finally:
        cursor.close()


def get_tournament_info(conn, tournament_id):
    """Retrieve tournament information."""

    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                t.TournamentID,
                t.TournamentName,
                t.StartDate,
                t.EndDate,
                t.MatchTypeID,
                mt.TypeName,
                t.RatingStatus

            FROM Tournament t

            JOIN MatchType mt
                ON t.MatchTypeID = mt.MatchTypeID

            WHERE t.TournamentID = %s
        """, (tournament_id,))

        return cursor.fetchone()

    finally:
        cursor.close()


def get_rated_tournaments(conn, match_type_id, tournament_id):
    """
    Retrieve all previously rated tournaments of the same
    match type, including the tournament currently being rated.
    """

    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                TournamentID,
                TournamentName,
                StartDate,
                EndDate,
                MatchTypeID,
                RatingStatus

            FROM Tournament

            WHERE MatchTypeID = %s
              AND (RatingStatus = 1 OR TournamentID = %s)

            ORDER BY StartDate, TournamentID
        """, (match_type_id, tournament_id))

        return cursor.fetchall()

    finally:
        cursor.close()



def preview_tournament_ratings(conn, tournament_id):
    """
    Replay rated tournaments chronologically.

    Display the selected tournament and only later matches
    whose ratings would change.

    Does not modify the database.
    """

    tournament = get_tournament_info(conn, tournament_id)

    if tournament is None:
        raise ValueError("Tournament not found.")

    tournaments = get_rated_tournaments(
        conn,
        tournament["MatchTypeID"],
        tournament_id
    )

    selected_order = (
        tournament["StartDate"],
        tournament_id
    )

    current_ratings = {}
    all_processed_matches = []

    # Replay all relevant tournaments chronologically.
    for item in tournaments:

        matches = get_tournament_matches(
            conn,
            item["TournamentID"]
        )

        if not matches:
            continue

        for match in matches:
            match["TournamentName"] = item["TournamentName"]
            match["TournamentStartDate"] = item["StartDate"]
            match["IsSelectedTournament"] = (
                item["TournamentID"] == tournament_id
            )

        processed, current_ratings = process_matches(
            matches,
            current_ratings
        )

        all_processed_matches.extend(processed)

    # Retrieve the old rating history for comparison.
    match_ids = [
        match["MatchID"]
        for match in all_processed_matches
    ]

    existing_history = get_existing_match_ratings(
        conn,
        match_ids
    )

    # Keep the selected matches and changed downstream matches.
    affected_matches = []

    for match in all_processed_matches:

        match_order = (
            match["TournamentStartDate"],
            match["TournamentID"]
        )

        is_selected = match["IsSelectedTournament"]

        is_after_selected = match_order > selected_order

        home_old = existing_history.get(
            (match["MatchID"], match["HomePlayer"])
        )

        road_old = existing_history.get(
            (match["MatchID"], match["RoadPlayer"])
        )

        # A match is affected if either player's saved
        # before/after rating differs from the new calculation.
        home_changed = (
            home_old is None
            or home_old["RatingBefore"] != match["HomeRatingBefore"]
            or home_old["RatingAfter"] != match["HomeRatingAfter"]
        )

        road_changed = (
            road_old is None
            or road_old["RatingBefore"] != match["RoadRatingBefore"]
            or road_old["RatingAfter"] != match["RoadRatingAfter"]
        )

        is_affected = home_changed or road_changed

        if is_selected or (is_after_selected and is_affected):

            match["IsAffected"] = (
                is_affected and not is_selected
            )

            affected_matches.append(match)

    # Identify tournaments that actually appear in the preview.
    affected_tournaments = []

    seen_tournament_ids = set()

    for match in affected_matches:

        tid = match["TournamentID"]

        if tid not in seen_tournament_ids:

            affected_tournaments.append({
                "TournamentID": tid,
                "TournamentName": match["TournamentName"],
                "IsSelectedTournament": match["IsSelectedTournament"]
            })

            seen_tournament_ids.add(tid)

    return {
        "tournament": tournament,
        "tournaments": tournaments,
        "matches": affected_matches,
        "all_matches": all_processed_matches,
        "affected_tournaments": affected_tournaments,
        "final_ratings": current_ratings
    }

def rate_tournament(conn, tournament_id):
    """
    Recalculate and save ratings for all rated tournaments
    of the selected tournament's match type.

    Updates RatingHistory, CurrentRating, and RatingStatus.
    """

    cursor = None

    try:
        # Generate the complete rating preview first.
        # This also checks that every match has a valid result.
        preview = preview_tournament_ratings(conn, tournament_id)

        matches = preview["matches"]
        final_ratings = preview["final_ratings"]
        tournaments = preview["tournaments"]

        # Make sure the selected tournament actually has matches.
        selected_matches = [
            match for match in matches
            if match["IsSelectedTournament"]
        ]

        if not selected_matches:
            raise ValueError("The selected tournament has no matches.")

        match_type_id = preview["tournament"]["MatchTypeID"]

        cursor = conn.cursor()

        # Remove old rating history for every match being replayed.
        for match in matches:
            cursor.execute("""
                DELETE FROM RatingHistory
                WHERE MatchID = %s
            """, (match["MatchID"],))

        # Prepare new rating history records.
        history_records = []

        for match in matches:
            history_records.append((
                match["HomePlayer"],
                match["MatchID"],
                match["HomeRatingBefore"],
                match["HomeRatingAfter"]
            ))

            history_records.append((
                match["RoadPlayer"],
                match["MatchID"],
                match["RoadRatingBefore"],
                match["RoadRatingAfter"]
            ))

        # Insert the new rating history.
        cursor.executemany("""
            INSERT INTO RatingHistory (
                PlayerID,
                MatchID,
                RatingBefore,
                RatingAfter
            )
            VALUES (%s, %s, %s, %s)
        """, history_records)

        # Update each player's current rating.
        current_records = [
            (player_id, match_type_id, rating)
            for player_id, rating in final_ratings.items()
        ]

        cursor.executemany("""
            INSERT INTO CurrentRating (
                PlayerID,
                MatchTypeID,
                Rating
            )
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE
                Rating = VALUES(Rating)
        """, current_records)

        # Mark the selected tournament as rated.
        cursor.execute("""
            UPDATE Tournament
            SET RatingStatus = 1
            WHERE TournamentID = %s
        """, (tournament_id,))

        # Save all changes together.
        conn.commit()

        return preview

    except Exception:
        conn.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()

def get_existing_match_ratings(conn, match_ids):
    """
    Retrieve previously saved rating history for a group of matches.
    Returns a dictionary keyed by (MatchID, PlayerID).
    """

    if not match_ids:
        return {}

    cursor = conn.cursor(dictionary=True)

    try:
        placeholders = ", ".join(["%s"] * len(match_ids))

        cursor.execute(f"""
            SELECT
                MatchID,
                PlayerID,
                RatingBefore,
                RatingAfter
            FROM RatingHistory
            WHERE MatchID IN ({placeholders})
        """, tuple(match_ids))

        history = cursor.fetchall()

        return {
            (row["MatchID"], row["PlayerID"]): row
            for row in history
        }

    finally:
        cursor.close()

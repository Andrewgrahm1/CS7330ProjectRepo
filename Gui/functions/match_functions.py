
from database import connect_db


def add_match(tournament_id, home_player, road_player, match_date,
              home_score=None, road_score=None):

    if home_player == road_player:
        raise ValueError("A player cannot play against themselves.")

    if (home_score is None) != (road_score is None):
        raise ValueError("Enter both scores or leave both blank.")

    conn = connect_db()
    cursor = conn.cursor(dictionary=True)

    try:
        # Check that the tournament exists
        cursor.execute(
            "SELECT TournamentID FROM Tournament WHERE TournamentID = %s",
            (tournament_id,)
        )

        if not cursor.fetchone():
            raise ValueError("Tournament not found.")

        # Check that both players exist
        cursor.execute(
            "SELECT ID FROM Player WHERE ID IN (%s, %s)",
            (home_player, road_player)
        )

        existing_players = cursor.fetchall()

        if len(existing_players) != 2:
            raise ValueError("One or both Player IDs do not exist.")

        # Find the next match order for this tournament
        cursor.execute(
            """
            SELECT COALESCE(MAX(MatchOrder), 0) + 1 AS NextOrder
            FROM TMatch
            WHERE TournamentID = %s
            """,
            (tournament_id,)
        )

        match_order = cursor.fetchone()["NextOrder"]

        # Insert the match
        cursor.execute(
            """
            INSERT INTO TMatch (
                TournamentID,
                HomePlayer,
                RoadPlayer,
                HomePlayerScore,
                RoadPlayerScore,
                MatchOrder,
                MatchDate
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                tournament_id,
                home_player,
                road_player,
                home_score,
                road_score,
                match_order,
                match_date
            )
        )

        conn.commit()
        return cursor.lastrowid

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()


def get_tournament_matches(tournament_id):
    conn = connect_db()
    cursor = conn.cursor(dictionary=True)

    try:
        sql = """
            SELECT
                tm.MatchID,
                tm.MatchOrder,
                tm.MatchDate,
                t.TournamentName,
                mt.TypeName AS MatchType,
                tm.HomePlayer AS HomePlayerID,
                CONCAT(h.FirstName, ' ', h.LastName) AS HomePlayer,
                tm.RoadPlayer AS RoadPlayerID,
                CONCAT(r.FirstName, ' ', r.LastName) AS RoadPlayer,
                tm.HomePlayerScore,
                tm.RoadPlayerScore,
                CASE
                    WHEN tm.HomePlayerScore IS NULL
                      OR tm.RoadPlayerScore IS NULL
                    THEN 'Incomplete'
                    WHEN tm.HomePlayerScore > tm.RoadPlayerScore
                    THEN CONCAT(h.FirstName, ' ', h.LastName, ' won')
                    WHEN tm.HomePlayerScore < tm.RoadPlayerScore
                    THEN CONCAT(r.FirstName, ' ', r.LastName, ' won')
                    ELSE 'Tie'
                END AS Result
            FROM TMatch tm
            JOIN Tournament t
                ON tm.TournamentID = t.TournamentID
            LEFT JOIN MatchType mt
                ON t.MatchTypeID = mt.MatchTypeID
            JOIN Player h
                ON tm.HomePlayer = h.ID
            JOIN Player r
                ON tm.RoadPlayer = r.ID
            WHERE tm.TournamentID = %s
            ORDER BY tm.MatchOrder, tm.MatchDate, tm.MatchID
        """

        cursor.execute(sql, (tournament_id,))
        return cursor.fetchall()

    finally:
        cursor.close()
        conn.close()


def get_incomplete_matches(tournament_id):
    conn = connect_db()
    cursor = conn.cursor(dictionary=True)

    try:
        sql = """
            SELECT
                tm.MatchID,
                tm.MatchOrder,
                tm.MatchDate,
                tm.HomePlayer,
                CONCAT(h.FirstName, ' ', h.LastName) AS HomePlayerName,
                tm.RoadPlayer,
                CONCAT(r.FirstName, ' ', r.LastName) AS RoadPlayerName
            FROM TMatch tm
            JOIN Player h
                ON tm.HomePlayer = h.ID
            JOIN Player r
                ON tm.RoadPlayer = r.ID
            WHERE tm.TournamentID = %s
              AND (
                    tm.HomePlayerScore IS NULL
                    OR tm.RoadPlayerScore IS NULL
                  )
            ORDER BY tm.MatchOrder, tm.MatchDate, tm.MatchID
        """

        cursor.execute(sql, (tournament_id,))
        return cursor.fetchall()

    finally:
        cursor.close()
        conn.close()


def update_match_result(match_id, home_score, road_score):
    conn = connect_db()
    cursor = conn.cursor()

    try:
        # Only update a match that is still incomplete
        cursor.execute(
            """
            SELECT MatchID
            FROM TMatch
            WHERE MatchID = %s
              AND (
                    HomePlayerScore IS NULL
                    OR RoadPlayerScore IS NULL
                  )
            """,
            (match_id,)
        )

        if cursor.fetchone() is None:
            raise ValueError("Match not found or already has a result.")

        cursor.execute(
            """
            UPDATE TMatch
            SET HomePlayerScore = %s,
                RoadPlayerScore = %s
            WHERE MatchID = %s
            """,
            (home_score, road_score, match_id)
        )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()

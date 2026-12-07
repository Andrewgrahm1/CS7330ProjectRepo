from database import connect_db
from datetime import date
from functions.helper_functions import display_state, normalize_state

def get_tournament_names():

    connection = connect_db()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT DISTINCT TournamentName
            FROM dbprog.Tournament
            ORDER BY TournamentName
        """)

        return [row[0] for row in cursor.fetchall()]

    finally:
        cursor.close()
        connection.close()

def get_tournament_locations():

    connection = connect_db()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT DISTINCT City, State
            FROM dbprog.Tournament
            ORDER BY City, State
        """)

        locations = cursor.fetchall()

        cities = sorted(set(row[0] for row in locations))
        states = sorted({display_state(row[1]) for row in locations if row[1]})

        return cities, states

    finally:
        cursor.close()
        connection.close()

def search_tournaments(
    tournament_name=None, city=None, state=None, *, range_start=None, range_end=None
):
    if (range_start is None) != (range_end is None):
        raise ValueError("Enter both dates for a tournament date range.")
    if range_start is not None and range_end < range_start:
        raise ValueError("The end date cannot be before the start date.")

    conn = connect_db()
    cursor = conn.cursor(dictionary=True)

    try:
        sql = """
            SELECT
                t.TournamentID,
                t.TournamentName,
                t.StartDate,
                t.EndDate,
                t.City,
                t.State,
                t.Upper_Age,
                t.Lower_Age,
                t.GenderRestriction,
                t.RatingStatus,
                t.MatchTypeID,
                t.StateRestriction,
                mt.TypeName AS MatchType
            FROM Tournament t
            LEFT JOIN MatchType mt
                ON t.MatchTypeID = mt.MatchTypeID
        """

        conditions = []
        params = []

        if tournament_name:
            conditions.append("t.TournamentName LIKE %s")
            params.append(f"%{tournament_name}%")

        if city:
            conditions.append("t.City LIKE %s")
            params.append(f"%{city}%")

        if state:
            try:
                state_code = normalize_state(state)
            except ValueError:
                conditions.append("LOWER(TRIM(t.State)) = %s")
                params.append(state.strip().lower())
            else:
                conditions.append(
                    "LOWER(TRIM(REGEXP_REPLACE(t.State, '[[:space:]]+', ' '))) IN (%s, %s)"
                )
                params.extend((state_code.lower(), display_state(state_code).lower()))

        if range_start is not None:
            conditions.append("t.StartDate <= %s AND t.EndDate >= %s")
            params.extend((range_end, range_start))

        if not conditions:
            raise ValueError("Enter at least one search criterion.")

        sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY t.StartDate DESC"

        cursor.execute(sql, tuple(params))

        return cursor.fetchall()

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
                t.MatchTypeID,
                tm.HomePlayer AS HomePlayerID,
                CONCAT(h.FirstName, ' ', h.LastName) AS HomePlayerName,
                tm.RoadPlayer AS RoadPlayerID,
                CONCAT(r.FirstName, ' ', r.LastName) AS RoadPlayerName,
                tm.HomePlayerScore,
                tm.RoadPlayerScore
            FROM TMatch tm
            JOIN Tournament t
                ON tm.TournamentID = t.TournamentID
            JOIN Player h
                ON tm.HomePlayer = h.ID
            JOIN Player r
                ON tm.RoadPlayer = r.ID
            WHERE tm.TournamentID = %s
            ORDER BY
                tm.MatchOrder,
                tm.MatchDate,
                tm.MatchID
        """
        cursor.execute(sql, (tournament_id,))
        return cursor.fetchall()

    finally:
        cursor.close()
        conn.close()

def get_tournament_standings(tournament_id):

    matches = get_tournament_matches(tournament_id)

    if not matches:
        return []

    match_type_id = matches[0]["MatchTypeID"]

    standings = {}

    for match in matches:

        players = [
            (match["HomePlayerID"], match["HomePlayerName"]),
            (match["RoadPlayerID"], match["RoadPlayerName"])
        ]

        for player_id, player_name in players:

            if player_id not in standings:
                standings[player_id] = {
                    "Player": player_name,
                    "Wins": 0,
                    "Ties": 0,
                    "Losses": 0,
                    "Points": 0,
                    "Current Rating": 100
                }

        home_score = match["HomePlayerScore"]
        road_score = match["RoadPlayerScore"]

        if home_score is None or road_score is None:
            continue

        home_id = match["HomePlayerID"]
        road_id = match["RoadPlayerID"]

        if home_score > road_score:
            standings[home_id]["Wins"] += 1
            standings[home_id]["Points"] += 2
            standings[road_id]["Losses"] += 1

        elif home_score < road_score:
            standings[road_id]["Wins"] += 1
            standings[road_id]["Points"] += 2
            standings[home_id]["Losses"] += 1

        else:
            standings[home_id]["Ties"] += 1
            standings[road_id]["Ties"] += 1
            standings[home_id]["Points"] += 1
            standings[road_id]["Points"] += 1

    conn = connect_db()
    cursor = conn.cursor(dictionary=True)

    try:
        player_ids = list(standings.keys())
        placeholders = ", ".join(["%s"] * len(player_ids))
        sql = f"""
            SELECT PlayerID, Rating
            FROM CurrentRating
            WHERE MatchTypeID = %s
            AND PlayerID IN ({placeholders})
        """
        cursor.execute(sql, (match_type_id, *player_ids))
        ratings = cursor.fetchall()
        for rating in ratings:
            player_id = rating["PlayerID"]
            standings[player_id]["Current Rating"] = rating["Rating"]

    finally:
        cursor.close()
        conn.close()

    results = list(standings.values())

    results.sort(
        key=lambda p: (
            -p["Points"],
            -p["Current Rating"],
            p["Player"]
        )
    )

    return results

def get_player_ratings(player_id):

    conn = connect_db()
    cursor = conn.cursor(dictionary=True)
    try:
        sql = """
            SELECT
                mt.TypeName AS MatchType,
                COALESCE(cr.Rating, 100) AS Rating
            FROM MatchType mt
            LEFT JOIN CurrentRating cr
                ON mt.MatchTypeID = cr.MatchTypeID
                AND cr.PlayerID = %s
            ORDER BY mt.MatchTypeID
        """

        cursor.execute(sql, (player_id,))
        return cursor.fetchall()

    finally:
        cursor.close()
        conn.close()

def get_player_match_statistics(player_id):

    conn = connect_db()
    cursor = conn.cursor(dictionary=True)
    try:
        sql = """
            SELECT
                COUNT(*) AS TotalMatches,
                SUM(
                    CASE
                        WHEN HomePlayerScore IS NOT NULL
                        AND RoadPlayerScore IS NOT NULL
                        THEN 1 ELSE 0
                    END
                ) AS CompletedMatches,
                SUM(
                    CASE
                        WHEN HomePlayerScore IS NULL
                        OR RoadPlayerScore IS NULL
                        THEN 1 ELSE 0
                    END
                ) AS IncompleteMatches,
                SUM(
                    CASE
                        WHEN HomePlayer = %s
                        AND HomePlayerScore > RoadPlayerScore
                        OR RoadPlayer = %s
                        AND RoadPlayerScore > HomePlayerScore
                        THEN 1 ELSE 0
                    END
                ) AS Wins,
                SUM(
                    CASE
                        WHEN HomePlayerScore IS NOT NULL
                        AND RoadPlayerScore IS NOT NULL
                        AND HomePlayerScore = RoadPlayerScore
                        THEN 1 ELSE 0
                    END
                ) AS Ties,
                SUM(
                    CASE
                        WHEN HomePlayer = %s
                        AND HomePlayerScore < RoadPlayerScore
                        OR RoadPlayer = %s
                        AND RoadPlayerScore < HomePlayerScore
                        THEN 1 ELSE 0
                    END
                ) AS Losses
            FROM TMatch
            WHERE HomePlayer = %s
            OR RoadPlayer = %s
        """

        cursor.execute(
            sql,
            (player_id, player_id, player_id, player_id, player_id, player_id)
        )

        result = cursor.fetchone()
        return {
            key: int(value) if value is not None else 0
            for key, value in result.items()
        }

    finally:
        cursor.close()
        conn.close()

def get_player_rating_history(player_id):

    conn = connect_db()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT MIN(Year) AS FirstYear
            FROM Registered
            WHERE ID = %s
            """,
            (player_id,)
        )

        registration = cursor.fetchone()
        if not registration or not registration["FirstYear"]:
            return []

        start_year = int(registration["FirstYear"])
        cursor.execute(
            """
            SELECT MatchTypeID, TypeName
            FROM MatchType
            ORDER BY MatchTypeID
            """
        )

        match_types = cursor.fetchall()        
        sql = """
            SELECT
                rh.RatingAfter,
                t.MatchTypeID,
                tm.MatchDate,
                tm.MatchOrder,
                tm.MatchID
            FROM RatingHistory rh
            JOIN TMatch tm
                ON rh.MatchID = tm.MatchID
            JOIN Tournament t
                ON tm.TournamentID = t.TournamentID
            WHERE rh.PlayerID = %s
            AND rh.RatingAfter IS NOT NULL
            ORDER BY
                tm.MatchDate,
                tm.MatchOrder,
                tm.MatchID
        """

        cursor.execute(sql, (player_id,))
        history = cursor.fetchall()
        current_ratings = {
            mt["MatchTypeID"]: 100
            for mt in match_types
        }

        results = []
        today = date.today()
        year = start_year
        month = 1
        history_index = 0

        while (year, month) <= (today.year, today.month):

            snapshot_date = date(year, month, 1)

            while history_index < len(history):

                match = history[history_index]

                if match["MatchDate"] >= snapshot_date:
                    break

                current_ratings[match["MatchTypeID"]] = match["RatingAfter"]
                history_index += 1

            row = {
                "Month": snapshot_date.strftime("%B %Y")
            }

            for mt in match_types:
                row[mt["TypeName"]] = current_ratings[mt["MatchTypeID"]]

            results.append(row)

            if month == 12:
                month = 1
                year += 1
            else:
                month += 1

        return results

    finally:
        cursor.close()
        conn.close()

def get_head_to_head_matches(player1_id=None, player2_id=None):
    if not (player1_id or player2_id):
        raise ValueError("Enter at least one Player ID.")


    conn = connect_db()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT ID FROM Player WHERE ID IN (%s, %s)",
            (player1_id, player2_id),
        )
        registered_ids = {row["ID"] for row in cursor.fetchall()}
        missing_players = [
            label
            for label, player_id in (("Player 1", player1_id), ("Player 2", player2_id))
            if player_id and player_id not in registered_ids
        ]
        if missing_players:
            fields = " and ".join(missing_players)
            raise ValueError(f"Enter a valid Player ID for {fields}. No matching player was found.")

        if player1_id and player2_id:
            match_filter = """
                (tm.HomePlayer = %s AND tm.RoadPlayer = %s)
                OR (tm.HomePlayer = %s AND tm.RoadPlayer = %s)
            """
            params = (player1_id, player2_id, player2_id, player1_id)
        else:
            player_id = player1_id or player2_id
            match_filter = "tm.HomePlayer = %s OR tm.RoadPlayer = %s"
            params = (player_id, player_id)

        sql = f"""
            SELECT
                tm.MatchID,
                tm.MatchDate,
                tm.MatchOrder,
                t.TournamentName,
                t.MatchTypeID,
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
            JOIN Player h
                ON tm.HomePlayer = h.ID
            JOIN Player r
                ON tm.RoadPlayer = r.ID
            JOIN Tournament t
                ON tm.TournamentID = t.TournamentID
            LEFT JOIN MatchType mt
                ON t.MatchTypeID = mt.MatchTypeID
            WHERE {match_filter}
            ORDER BY
                tm.MatchDate,
                tm.MatchOrder,
                tm.MatchID
        """
        cursor.execute(sql, params)
        return cursor.fetchall()

    finally:
        cursor.close()
        conn.close()
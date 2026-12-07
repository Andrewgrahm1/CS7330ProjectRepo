from database import connect_db
from functions.helper_functions import display_state, normalize_state

def add_match(tournament_id, home_player, road_player, match_date,
              home_score=None, road_score=None):

    if home_player == road_player:
        raise ValueError("A player cannot play against themselves.")

    if (home_score is None) != (road_score is None):
        raise ValueError("Enter both scores or leave both blank.")

    conn = connect_db()
    cursor = conn.cursor(dictionary=True)

    try:
        conn.start_transaction()
        cursor.execute(
            """
            SELECT StartDate, EndDate, Lower_Age, Upper_Age, GenderRestriction, StateRestriction
            FROM Tournament WHERE TournamentID = %s FOR UPDATE
            """,
            (tournament_id,)
        )

        tournament = cursor.fetchone()
        if tournament is None:
            raise ValueError("Tournament not found.")

        start_date = tournament["StartDate"]
        end_date = tournament["EndDate"]
        if match_date is None or not start_date <= match_date <= end_date:
            raise ValueError(f"Match Date must be from {start_date} through {end_date}.")

        cursor.execute(
            """
            SELECT ID, Birthday, Gender FROM Player
            WHERE ID IN (%s, %s)
            ORDER BY ID
            FOR UPDATE
            """,
            (home_player, road_player)
        )

        players = {row["ID"]: row for row in cursor.fetchall()}
        missing_home = home_player not in players
        missing_road = road_player not in players

        if missing_home and missing_road:
            raise ValueError("Home Player ID and Road Player ID do not exist.")
        if missing_home:
            raise ValueError("Home Player ID does not exist.")
        if missing_road:
            raise ValueError("Road Player ID does not exist.")

        match_year = f"{match_date.year:04d}"
        cursor.execute(
            """
            SELECT ID, State FROM Registered
            WHERE ID IN (%s, %s) AND `Year` = %s
            FOR SHARE
            """,
            (home_player, road_player, match_year),
        )
        registration_states = {row["ID"]: row["State"] for row in cursor.fetchall()}
        missing_home_registration = home_player not in registration_states
        missing_road_registration = road_player not in registration_states

        if missing_home_registration and missing_road_registration:
            raise ValueError(f"Home Player and Road Player are not registered for {match_year}.")
        if missing_home_registration:
            raise ValueError(f"Home Player is not registered for {match_year}.")
        if missing_road_registration:
            raise ValueError(f"Road Player is not registered for {match_year}.")

        min_age = tournament["Lower_Age"]
        max_age = tournament["Upper_Age"]
        if min_age is not None or max_age is not None:
            age_errors = []
            for role, player_id in (("Home Player", home_player), ("Road Player", road_player)):
                birthday = players[player_id]["Birthday"]
                age = start_date.year - birthday.year - (
                    (start_date.month, start_date.day) < (birthday.month, birthday.day)
                )

                if min_age is not None and age < min_age:
                    age_errors.append(f"{role} is {age} and must be at least {min_age}.")
                elif max_age is not None and age > max_age:
                    age_errors.append(f"{role} is {age} and must be at most {max_age}.")

            if age_errors:
                raise ValueError(
                    f"Age requirements on the tournament start date ({start_date}): "
                    + " ".join(age_errors)
                )

        gender_restriction = tournament["GenderRestriction"]
        if gender_restriction is not None:
            required_gender = gender_restriction.upper()
            ineligible_players = [
                role
                for role, player_id in (("Home Player", home_player), ("Road Player", road_player))
                if players[player_id]["Gender"].upper() != required_gender
            ]
            if ineligible_players:
                roles = " and ".join(ineligible_players)
                gender_label = {"M": "Male", "F": "Female"}[required_gender]
                raise ValueError(f"Tournament gender requirement ({gender_label}) not met by {roles}.")

        state_restriction = tournament["StateRestriction"]
        if state_restriction is not None:
            required_state = normalize_state(state_restriction)
            ineligible_players = []
            for role, player_id in (("Home Player", home_player), ("Road Player", road_player)):
                try:
                    player_state = normalize_state(registration_states[player_id])
                except ValueError:
                    player_state = None
                if player_state != required_state:
                    ineligible_players.append(role)

            if ineligible_players:
                roles = " and ".join(ineligible_players)
                state_name = display_state(required_state)
                raise ValueError(
                    f"Registration in {state_name} is required for {match_year}. "
                    f"State requirement not met by {roles}."
                )

        cursor.execute(
            """
            SELECT PlayerID FROM Directors
            WHERE TournamentID = %s AND PlayerID IN (%s, %s)
            FOR SHARE
            """,
            (tournament_id, home_player, road_player),
        )
        director_ids = {row["PlayerID"] for row in cursor.fetchall()}
        blocked_roles = [
            role
            for role, player_id in (("Home Player", home_player), ("Road Player", road_player))
            if player_id in director_ids
        ]
        if blocked_roles:
            roles = " and ".join(blocked_roles)
            raise ValueError(f"Tournament directors cannot play in this tournament. Check {roles}.")

        cursor.execute(
            """
            SELECT HomePlayer, RoadPlayer
            FROM TMatch
            WHERE MatchDate = %s AND TournamentID <> %s
              AND (HomePlayer IN (%s, %s) OR RoadPlayer IN (%s, %s))
            """,
            (match_date, tournament_id, home_player, road_player, home_player, road_player),
        )
        conflicting_player_ids = {
            row[column]
            for row in cursor.fetchall()
            for column in ("HomePlayer", "RoadPlayer")
        }
        conflicts = [
            role
            for role, player_id in (("Home Player", home_player), ("Road Player", road_player))
            if player_id in conflicting_player_ids
        ]
        if conflicts:
            roles = " and ".join(conflicts)
            raise ValueError(f"Already scheduled in another tournament on {match_date}: {roles}.")

        cursor.execute(
            """
            SELECT COALESCE(MAX(MatchOrder), 0) + 1 AS NextOrder
            FROM TMatch
            WHERE TournamentID = %s
            """,
            (tournament_id,),
        )
        match_order = cursor.fetchone()["NextOrder"]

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
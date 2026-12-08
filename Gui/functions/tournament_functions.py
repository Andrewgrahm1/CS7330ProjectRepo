from mysql.connector import IntegrityError, errorcode
from database import connect_db
from functions.helper_functions import normalize_state

def get_tournaments():
    conn = connect_db()
    cursor = conn.cursor(dictionary=True)

    try:
        sql = """
            SELECT
                t.TournamentID,
                t.TournamentName,
                t.StartDate,
                t.EndDate,
                t.MatchTypeID,
                mt.TypeName AS MatchType
            FROM Tournament t
            LEFT JOIN MatchType mt
                ON t.MatchTypeID = mt.MatchTypeID
            ORDER BY t.StartDate DESC
        """
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

def get_match_types():
    with connect_db() as conn, conn.cursor(dictionary=True) as cursor:
        cursor.execute(
            "SELECT MatchTypeID, TypeName FROM dbprog.MatchType ORDER BY MatchTypeID"
        )
        return cursor.fetchall()

def lock_rating_catalog(cursor):
    cursor.execute("SELECT GET_LOCK(%s, %s)", ("dbprog.rating_catalog", 10))
    if cursor.fetchone()[0] != 1:
        raise ValueError("Player or match type setup is busy. Please try again.")

def create_match_type(type_name):
    type_name = type_name.strip()
    if not type_name or len(type_name) > 100:
        raise ValueError("Enter a match type name from 1 to 100 characters.")

    with connect_db() as conn, conn.cursor() as cursor:
        try:
            lock_rating_catalog(cursor)
            cursor.execute("SELECT 1 FROM dbprog.MatchType WHERE TypeName = %s LIMIT 1", (type_name,))
            if cursor.fetchone() is not None:
                raise ValueError("A match type with that name already exists.")

            cursor.execute("SELECT COALESCE(MAX(MatchTypeID), 0) + 1 FROM dbprog.MatchType")
            match_type_id = cursor.fetchone()[0]
            cursor.execute(
                "INSERT INTO dbprog.MatchType (MatchTypeID, TypeName) VALUES (%s, %s)",
                (match_type_id, type_name),
            )
            cursor.execute(
                """
                INSERT INTO dbprog.CurrentRating (PlayerID, MatchTypeID)
                SELECT ID, %s FROM dbprog.Player
                """,
                (match_type_id,),
            )
            player_count = cursor.rowcount
            conn.commit()
            return player_count
        except IntegrityError as error:
            conn.rollback()
            if error.errno == errorcode.ER_DUP_ENTRY:
                raise ValueError("The match type could not be created because its name or ID is already in use.") from error
            raise
        except Exception:
            conn.rollback()
            raise

def parse_tournament_age(value, label):
    if value is None:
        return None
    if isinstance(value, str):
        value = value.strip()
        if value.isascii() and value.isdecimal() and len(value.lstrip("0")) <= 3:
            value = int(value.lstrip("0") or "0")
    if type(value) is not int or not 1 <= value <= 120:
        raise ValueError(f"{label} must be a whole number from 1 to 120.")
    return value

def get_chief_director_options():
    with connect_db() as conn, conn.cursor() as cursor:
        cursor.execute(
            """
            SELECT ID, FirstName, LastName
            FROM dbprog.Player
            ORDER BY LastName, FirstName, ID
            """
        )
        return {
            player_id: f"{first_name} {last_name} ({player_id})"
            for player_id, first_name, last_name in cursor.fetchall()
        }


def create_tournament(
    *,
    tournament_name,
    start_date,
    end_date,
    city,
    state,
    match_type_id,
    chief_director_id,
    min_age=None,
    max_age=None,
    gender=None,
    rated=False,
    registration_state=None,
):
    if not chief_director_id:
        raise ValueError("Please select a Chief Director.")

    min_age = parse_tournament_age(min_age, "Minimum Age")
    max_age = parse_tournament_age(max_age, "Maximum Age")
    if min_age is not None and max_age is not None and max_age < min_age:
        raise ValueError("Maximum Age must be greater than or equal to Minimum Age.")

    with connect_db() as conn, conn.cursor() as cursor:
        conn.start_transaction()
        try:
            cursor.execute(
                "SELECT ID FROM dbprog.Player WHERE ID = %s FOR SHARE",
                (chief_director_id,),
            )
            if cursor.fetchone() is None:
                raise ValueError("The selected Chief Director no longer exists. Select another player.")

            cursor.execute(
                """
                INSERT INTO dbprog.Tournament (
                    StartDate, EndDate, TournamentName, City, State,
                    Upper_Age, Lower_Age, GenderRestriction, RatingStatus,
                    MatchTypeID, StateRestriction
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    start_date, end_date, tournament_name.strip(),
                    city.strip(), normalize_state(state), max_age, min_age, gender,
                    int(rated), match_type_id, normalize_state(registration_state),
                ),
            )
            tournament_id = cursor.lastrowid
            cursor.execute(
                """
                INSERT INTO dbprog.Directors (PlayerID, TournamentID, DirectorRole)
                VALUES (%s, %s, 'chief')
                """,
                (chief_director_id, tournament_id),
            )
            conn.commit()
        except IntegrityError as error:
            conn.rollback()
            if error.errno == errorcode.ER_DUP_ENTRY:
                raise ValueError(
                    "A tournament with that name and start date already exists."
                ) from error
            if error.errno == errorcode.ER_NO_REFERENCED_ROW_2:
                raise ValueError("That match type is no longer available. Select another.") from error
            raise
        except Exception:
            conn.rollback()
            raise

def get_tournament_directors(tournament_id):
    with connect_db() as conn, conn.cursor(dictionary=True) as cursor:
        cursor.execute(
            """
            SELECT d.PlayerID AS `Player ID`,
                   CONCAT(p.FirstName, ' ', p.LastName) AS Director,
                   CASE WHEN d.DirectorRole = 'chief' THEN 'Chief' ELSE 'Assistant' END AS Role
            FROM dbprog.Directors d
            JOIN dbprog.Player p ON p.ID = d.PlayerID
            WHERE d.TournamentID = %s
            ORDER BY (d.DirectorRole = 'chief') DESC, p.LastName, p.FirstName, d.PlayerID
            """,
            (tournament_id,),
        )
        return cursor.fetchall()

def assign_tournament_director(tournament_id, player_id, role):
    player_id = player_id.strip()
    if len(player_id) != 8 or not (player_id.isascii() and player_id.isdigit()):
        raise ValueError("Director Player ID must contain exactly 8 digits.")
    if role not in ("chief", "assistant"):
        raise ValueError("Choose Chief or Assistant.")

    with connect_db() as conn, conn.cursor() as cursor:
        conn.start_transaction()
        try:
            cursor.execute(
                "SELECT TournamentID FROM dbprog.Tournament WHERE TournamentID = %s FOR UPDATE",
                (tournament_id,),
            )
            if cursor.fetchone() is None:
                raise ValueError("This tournament no longer exists.")

            cursor.execute(
                """
                SELECT 1 FROM dbprog.TMatch
                WHERE TournamentID = %s AND (HomePlayer = %s OR RoadPlayer = %s)
                LIMIT 1
                """,
                (tournament_id, player_id, player_id),
            )
            if cursor.fetchone() is not None:
                raise ValueError(
                    "This player is already entered in a match for this tournament "
                    "and cannot be assigned as a director."
                )

            if role == "chief":
                cursor.execute(
                    """
                    SELECT PlayerID FROM dbprog.Directors
                    WHERE TournamentID = %s AND DirectorRole = 'chief'
                    LIMIT 1 FOR UPDATE
                    """,
                    (tournament_id,),
                )
                if cursor.fetchone() is not None:
                    raise ValueError("This tournament already has a chief director.")

            cursor.execute(
                """
                INSERT INTO dbprog.Directors (PlayerID, TournamentID, DirectorRole)
                VALUES (%s, %s, %s)
                """,
                (player_id, tournament_id, role),
            )
            conn.commit()
        except IntegrityError as error:
            conn.rollback()
            if error.errno == errorcode.ER_DUP_ENTRY:
                raise ValueError("This player is already a director for this tournament.") from error
            if error.errno == errorcode.ER_NO_REFERENCED_ROW_2:
                raise ValueError("No player was found with that Player ID.") from error
            raise
        except Exception:
            conn.rollback()
            raise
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

def create_tournament(
    *,
    tournament_name,
    start_date,
    end_date,
    city,
    state,
    match_type_id,
    min_age=None,
    max_age=None,
    gender=None,
    rated=False,
    registration_state=None,
):
    with connect_db() as conn, conn.cursor() as cursor:
        try:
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


from database import connect_db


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

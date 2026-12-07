from database import connect_db
from functions.helper_functions import normalize_state
from functions.tournament_functions import lock_rating_catalog
import mysql.connector

def register_player(player_id, first_name, last_name,
                    gender, birthday, year, city, state):
    conn = connect_db()
    cursor = conn.cursor()
    try:
        lock_rating_catalog(cursor)
        sql_player = """
            INSERT INTO Player
            (ID, FirstName, LastName, Gender, Birthday)
            VALUES (%s, %s, %s, %s, %s)
        """

        cursor.execute(sql_player, (
            player_id,
            first_name,
            last_name,
            gender,
            birthday
        ))

        sql_registration = """
            INSERT INTO Registered
            (ID, Year, City, State)
            VALUES (%s, %s, %s, %s)
        """

        cursor.execute(sql_registration, (
            player_id,
            str(year),
            city,
            normalize_state(state)
        ))

        cursor.execute(
            """
            INSERT INTO CurrentRating (PlayerID, MatchTypeID)
            SELECT %s, MatchTypeID
            FROM MatchType
            """,
            (player_id,),
        )

        conn.commit()
        return True

    except mysql.connector.IntegrityError as e:
        conn.rollback()
        raise ValueError(
            "Player ID already exists or registration is invalid."
        ) from e

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()

def register_existing_player(player_id, year, city, state):

    conn = connect_db()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "SELECT ID FROM Player WHERE ID = %s",
            (player_id,)
        )

        if cursor.fetchone() is None:
            raise ValueError("Player ID does not exist.")

        sql = """
            INSERT INTO Registered
            (ID, Year, City, State)
            VALUES (%s, %s, %s, %s)
        """

        cursor.execute(sql, (
            player_id,
            str(year),
            city,
            normalize_state(state)
        ))

        conn.commit()
        return True

    except mysql.connector.IntegrityError as e:
        conn.rollback()
        raise ValueError(
            "This player is already registered for that year."
        ) from e

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()

def get_player(player_id=None,player_name = None):

    conn = connect_db()
    cursor = conn.cursor(dictionary=True)

    try:
        sql = """
            SELECT
                p.ID,
                p.FirstName,
                p.LastName,
                p.Gender,
                p.Birthday,
                r.Year,
                r.City,
                r.State
            FROM Player p
            LEFT JOIN Registered r ON p.ID = r.ID
        """

        conditions = []
        params = []

        if player_id:
            conditions.append("p.ID = %s")
            params.append(player_id)

        if player_name:
            conditions.append("""
                (
                    CONCAT(p.FirstName, ' ', p.LastName) LIKE %s
                    OR p.FirstName LIKE %s
                    OR p.LastName LIKE %s
                )
            """)

            search_name = f"%{player_name}%"

            params.extend([
                search_name,
                search_name,
                search_name
            ])

        if not conditions:
            raise ValueError("Enter a Player ID or Player Name.")

        sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY p.LastName, p.FirstName, r.Year"

        cursor.execute(sql, tuple(params))

        return cursor.fetchall()

    finally:
        cursor.close()
        conn.close()

def update_registration_location(player_id, year, city, state, original_location):
    city = city.strip()
    state = normalize_state(state)
    if not city or not state or len(city) > 50 or len(state) > 50:
        raise ValueError("Enter a city and state of up to 50 characters each.")

    conn = connect_db()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "SELECT City, State FROM Registered WHERE ID = %s AND Year = %s FOR UPDATE",
            (player_id, str(year)),
        )
        current_location = cursor.fetchone()
        if current_location is None:
            raise ValueError("That registration no longer exists. Look up the player again.")

        new_location = (city, state)
        if current_location != new_location:
            if current_location != original_location:
                raise ValueError("The registration has changed. Look up the player again.")
            cursor.execute(
                "UPDATE Registered SET City = %s, State = %s WHERE ID = %s AND Year = %s",
                (city, state, player_id, str(year)),
            )
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()
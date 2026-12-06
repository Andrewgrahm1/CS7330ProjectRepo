# Register Player 

# Register Existing Player

# Get Player


from database import connect_db
import mysql.connector


# Register a completely new player
def register_player(player_id, first_name, last_name,
                    gender, birthday, year, city, state):

    conn = connect_db()
    cursor = conn.cursor()

    try:
        # Insert player information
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

        # Insert the player's registration
        sql_registration = """
            INSERT INTO Registered
            (ID, Year, City, State)
            VALUES (%s, %s, %s, %s)
        """

        cursor.execute(sql_registration, (
            player_id,
            str(year),
            city,
            state
        ))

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


# Register an existing player for another year
def register_existing_player(player_id, year, city, state):

    conn = connect_db()
    cursor = conn.cursor()

    try:
        # Check that the player exists
        cursor.execute(
            "SELECT ID FROM Player WHERE ID = %s",
            (player_id,)
        )

        if cursor.fetchone() is None:
            raise ValueError("Player ID does not exist.")

        # Insert the new registration
        sql = """
            INSERT INTO Registered
            (ID, Year, City, State)
            VALUES (%s, %s, %s, %s)
        """

        cursor.execute(sql, (
            player_id,
            str(year),
            city,
            state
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


# Retrieve a player's information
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

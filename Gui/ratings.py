import math

START_RATING = 100
MIN_RATING = 10

def k_factor(rating):
    if rating < 500:
        return 50
    if rating <= 2000:
        return 20
    return 10

def expected_scores(home_rating, road_rating):
    eh = 1 / (1 + 10 ** ((road_rating - home_rating) / 400)) + 0.01
    er = 1 / (1 + 10 ** ((home_rating - road_rating) / 400)) - 0.01
    return min(eh, 1.0), max(er, 0.0)

def round_half_up(x):
    return math.floor(round(x, 6) + 0.5)

def rate_match(home_rating, road_rating, home_score, road_score):
    eh, er = expected_scores(home_rating, road_rating)
    new_home = home_rating + k_factor(home_rating) * (home_score - eh)
    new_road = road_rating + k_factor(road_rating) * (road_score - er)
    return (max(MIN_RATING, round_half_up(new_home)),
            max(MIN_RATING, round_half_up(new_road)))

def list_tournaments(conn):
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT t.TournamentID, t.TournamentName, t.StartDate, t.EndDate,
               mt.TypeName,
               CASE WHEN t.RatingStatus = 1 THEN 1 ELSE 0 END AS Rated
        FROM Tournament t
        LEFT JOIN MatchType mt ON mt.MatchTypeID = t.MatchTypeID
        ORDER BY t.StartDate DESC, t.TournamentName
    """)
    rows = cur.fetchall()
    cur.close()
    return rows

def get_unfinished_matches(conn, tournament_id):
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT m.MatchID, m.MatchOrder, m.MatchDate,
               m.HomePlayer, CONCAT(h.FirstName, ' ', h.LastName) AS HomeName,
               m.RoadPlayer, CONCAT(r.FirstName, ' ', r.LastName) AS RoadName
        FROM TMatch m
        JOIN Player h ON h.ID = m.HomePlayer
        JOIN Player r ON r.ID = m.RoadPlayer
        WHERE m.TournamentID = %s
          AND (m.HomePlayerScore IS NULL OR m.RoadPlayerScore IS NULL)
        ORDER BY m.MatchOrder ASC, m.MatchID ASC
    """, (tournament_id,))
    rows = cur.fetchall()
    cur.close()
    return rows

def set_match_result(conn, match_id, home_score, road_score):
    home_score, road_score = float(home_score), float(road_score)
    if not (0 <= home_score <= 1 and 0 <= road_score <= 1):
        raise ValueError("Each score must be between 0 and 1.")
    if abs(home_score + road_score - 1) > 1e-9:
        raise ValueError("The two scores must add up to 1.")
    cur = conn.cursor()
    cur.execute("""
        UPDATE TMatch SET HomePlayerScore = %s, RoadPlayerScore = %s
        WHERE MatchID = %s
    """, (home_score, road_score, match_id))
    conn.commit()
    cur.close()

def remove_match(conn, match_id):
    cur = conn.cursor()
    cur.execute("DELETE FROM RatingHistory WHERE MatchID = %s", (match_id,))
    cur.execute("DELETE FROM TMatch WHERE MatchID = %s", (match_id,))
    conn.commit()
    cur.close()

def rate_tournament(conn, tournament_id):
    if get_unfinished_matches(conn, tournament_id):
        raise ValueError("This tournament still has matches without a result. "
                         "Enter their results or remove them first.")

    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT t.TournamentID, t.MatchTypeID, t.StartDate, t.EndDate, mt.TypeName
        FROM Tournament t
        LEFT JOIN MatchType mt ON mt.MatchTypeID = t.MatchTypeID
        WHERE t.TournamentID = %s
    """, (tournament_id,))
    target = cur.fetchone()
    if target is None:
        cur.close()
        raise ValueError("Tournament not found.")
    if target["MatchTypeID"] is None:
        cur.close()
        raise ValueError("This tournament has no match type set.")
    type_id = target["MatchTypeID"]

    try:
        if conn.in_transaction:
            conn.commit()
        conn.start_transaction()

        cur.execute("UPDATE Tournament SET RatingStatus = 1 WHERE TournamentID = %s",
                    (tournament_id,))

        cur.execute("""
            DELETE rh FROM RatingHistory rh
            JOIN TMatch m ON m.MatchID = rh.MatchID
            JOIN Tournament t ON t.TournamentID = m.TournamentID
            WHERE t.MatchTypeID = %s
        """, (type_id,))
        cur.execute("DELETE FROM CurrentRating WHERE MatchTypeID = %s", (type_id,))

        cur.execute("""
            SELECT TournamentID, TournamentName, StartDate, EndDate
            FROM Tournament
            WHERE MatchTypeID = %s AND RatingStatus = 1
            ORDER BY StartDate, EndDate, TournamentID
        """, (type_id,))
        rated_tournaments = cur.fetchall()

        ratings = {}
        log = []
        for t in rated_tournaments:
            if t["TournamentID"] == tournament_id:
                position = "this"
            elif (t["StartDate"], t["EndDate"]) < (target["StartDate"], target["EndDate"]):
                position = "earlier"
            else:
                position = "later"
            entry = {"id": t["TournamentID"], "name": t["TournamentName"],
                     "start": t["StartDate"], "end": t["EndDate"],
                     "position": position, "matches": []}

            cur.execute("""
                SELECT m.MatchID, m.MatchDate,
                       m.HomePlayer, CONCAT(h.FirstName, ' ', h.LastName) AS HomeName,
                       m.RoadPlayer, CONCAT(r.FirstName, ' ', r.LastName) AS RoadName,
                       m.HomePlayerScore, m.RoadPlayerScore
                FROM TMatch m
                JOIN Player h ON h.ID = m.HomePlayer
                JOIN Player r ON r.ID = m.RoadPlayer
                WHERE m.TournamentID = %s
                  AND m.HomePlayerScore IS NOT NULL AND m.RoadPlayerScore IS NOT NULL
                ORDER BY m.MatchID
            """, (t["TournamentID"],))

            for m in cur.fetchall():
                hb = ratings.get(m["HomePlayer"], START_RATING)
                rb = ratings.get(m["RoadPlayer"], START_RATING)
                ha, ra = rate_match(hb, rb, m["HomePlayerScore"], m["RoadPlayerScore"])
                ratings[m["HomePlayer"]] = ha
                ratings[m["RoadPlayer"]] = ra

                hist = conn.cursor()
                hist.executemany("""
                    INSERT INTO RatingHistory (PlayerID, MatchID, RatingBefore, RatingAfter)
                    VALUES (%s, %s, %s, %s)
                """, [(m["HomePlayer"], m["MatchID"], hb, ha),
                      (m["RoadPlayer"], m["MatchID"], rb, ra)])
                hist.close()

                entry["matches"].append({
                    "match_id": m["MatchID"], "date": m["MatchDate"],
                    "home_id": m["HomePlayer"], "home_name": m["HomeName"],
                    "road_id": m["RoadPlayer"], "road_name": m["RoadName"],
                    "home_score": m["HomePlayerScore"], "road_score": m["RoadPlayerScore"],
                    "home_before": hb, "home_after": ha,
                    "road_before": rb, "road_after": ra,
                })
            log.append(entry)

        if ratings:
            cr = conn.cursor()
            cr.executemany("""
                INSERT INTO CurrentRating (PlayerID, MatchTypeID, Rating)
                VALUES (%s, %s, %s)
            """, [(pid, type_id, r) for pid, r in ratings.items()])
            cr.close()

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()

    return {"type_name": target["TypeName"], "tournaments": log}

def get_all_rating_history(conn):
    with conn.cursor(dictionary=True) as cursor:
        cursor.execute("""
            SELECT m.MatchDate AS Date, rh.PlayerID AS `Player ID`,
                   CONCAT(p.FirstName, ' ', p.LastName) AS Player,
                   mt.TypeName AS `Match Type`,
                   t.TournamentName AS Tournament, m.MatchOrder AS `Match Order`,
                   rh.RatingBefore AS `Rating Before`, rh.RatingAfter AS `Rating After`
            FROM RatingHistory rh
            JOIN Player p ON p.ID = rh.PlayerID
            JOIN TMatch m ON m.MatchID = rh.MatchID
            JOIN Tournament t ON t.TournamentID = m.TournamentID
            JOIN MatchType mt ON mt.MatchTypeID = t.MatchTypeID
            ORDER BY m.MatchDate, t.TournamentID, m.MatchOrder, m.MatchID, rh.PlayerID
        """)
        return cursor.fetchall()

def get_rating(conn, player_id, match_type_id):
    cur = conn.cursor()
    cur.execute("SELECT Rating FROM CurrentRating WHERE PlayerID = %s AND MatchTypeID = %s",
                (player_id, match_type_id))
    row = cur.fetchone()
    cur.close()
    return row[0] if row else START_RATING

if __name__ == "__main__":
    tests = [
        ((100, 100, 1, 0), (125, 76)),
        ((100, 100, 0.5, 0.5), (100, 101)),
        ((1200, 900, 0.5, 0.5), (1193, 907)),
        ((12, 100, 0, 1), (10, 119)),
        ((2100, 2100, 1, 0), (2105, 2095)),
    ]
    for (rh, rr, hs, rs), expected in tests:
        got = rate_match(rh, rr, hs, rs)
        status = "OK  " if got == expected else "FAIL"
        print(f"{status} home {rh} vs road {rr}, score {hs}-{rs} -> {got} (expected {expected})")
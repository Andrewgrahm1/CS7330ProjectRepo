"""
try_rating.py - test the rating update from the command line, before the GUI exists.

Uses only the test data (Blitz tournaments 101-104), so it doesn't touch
anyone else's data. Run "test_data_ratings.sql" again in Workbench to reset.

Run from the Gui folder:  python try_rating.py
"""
from database import connect_db
import ratings


def show(result):
    print(f"\nMatch type: {result['type_name']}")
    for t in result["tournaments"]:
        label = {"this": "RATED NOW", "earlier": "earlier, unchanged",
                 "later": "later, RE-RATED"}[t["position"]]
        print(f"\n  {t['name']} ({t['start']}) [{label}]")
        for m in t["matches"]:
            print(f"    Match {m['match_id']}: {m['home_name']} {m['home_score']:g} - "
                  f"{m['road_score']:g} {m['road_name']}   ->   "
                  f"{m['home_name']}: {m['home_before']} -> {m['home_after']}, "
                  f"{m['road_name']}: {m['road_before']} -> {m['road_after']}")


def find(conn, name):
    for t in ratings.list_tournaments(conn):
        if t["TournamentName"] == name:
            return t
    raise SystemExit(f"Tournament '{name}' not found. Did you run test_data_ratings.sql?")


conn = connect_db()

# Test 1: rate the LATER tournament first
print("=" * 70)
print("TEST 1: rate Austin Blitz Open (March) before Dallas Blitz Cup (January)")
show(ratings.rate_tournament(conn, find(conn, "Austin Blitz Open")["TournamentID"]))

# Test 2: now rate the EARLIER one - Austin must be re-rated
print("\n" + "=" * 70)
print("TEST 2: now rate Dallas Blitz Cup (January) - Austin should be re-rated")
show(ratings.rate_tournament(conn, find(conn, "Dallas Blitz Cup")["TournamentID"]))

# Test 3: a tournament with unfinished matches must be refused
print("\n" + "=" * 70)
print("TEST 3: Plano Blitz Classic has matches without a result")
plano = find(conn, "Plano Blitz Classic")["TournamentID"]
for m in ratings.get_unfinished_matches(conn, plano):
    print(f"  No result: match {m['MatchID']}, {m['HomeName']} vs {m['RoadName']}")
try:
    ratings.rate_tournament(conn, plano)
    print("  FAIL: it was rated anyway")
except ValueError as e:
    print(f"  OK, refused: {e}")

# Test 4: bad scores must be rejected
print("\n" + "=" * 70)
print("TEST 4: scores that don't add up to 1 must be rejected")
try:
    ratings.set_match_result(conn, 1020, 0.7, 0.7)
    print("  FAIL: bad scores were accepted")
except ValueError as e:
    print(f"  OK, rejected: {e}")

conn.close()

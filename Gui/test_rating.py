from functions.rating_functions import process_matches
from functions.rating_functions import round_rating
from functions.rating_functions import (
    get_k_factor,
    calculate_expected_scores,
    calculate_new_ratings
)


def check_test(name, actual, expected, tolerance=0.000001):
    """Compare actual and expected values."""
    passed = abs(actual - expected) <= tolerance

    if passed:
        print(f"PASS: {name}")
    else:
        print(f"FAIL: {name} | Expected {expected}, got {actual}")

    return passed


passed_tests = 0
total_tests = 0


def test(name, actual, expected, tolerance=0.000001):
    global passed_tests, total_tests

    total_tests += 1
    if check_test(name, actual, expected, tolerance):
        passed_tests += 1


print("\n===== TEST 1: K-FACTOR =====")

test("Rating below 500", get_k_factor(100), 50)
test("Rating at 500", get_k_factor(500), 20)
test("Rating at 2000", get_k_factor(2000), 20)
test("Rating above 2000", get_k_factor(2001), 10)


print("\n===== TEST 2: EXPECTED SCORES =====")

home, road = calculate_expected_scores(100, 100)

test("Home expected score", home, 0.51)
test("Road expected score", road, 0.49)


print("\n===== TEST 3: SINGLE MATCH =====")

home, road = calculate_new_ratings(100, 100, 1.0, 0.0)

test("Home wins", home, 124.5)
test("Road loses", road, 75.5)


print("\n===== TEST 4: DRAW =====")

home, road = calculate_new_ratings(100, 100, 0.5, 0.5)

test("Home draw rating", home, 99.5)
test("Road draw rating", road, 100.5)


print("\n===== TEST 5: DIFFERENT STARTING RATINGS =====")

home, road = calculate_new_ratings(600, 1200, 1.0, 0.0)

test("Home rating", home, 619.1869313993657)
test("Road rating", road, 1180.8130686006343)


print("\n===== TEST 6: SEQUENTIAL MATCHES =====")

# Match 1: Player A beats Player B
player_a, player_b = calculate_new_ratings(
    100, 100, 1.0, 0.0
)

test("Player A after match 1", player_a, 124.5)
test("Player B after match 1", player_b, 75.5)

# Match 2: Player A beats Player C
# Player A must start with 124.5, not 100.
player_a, player_c = calculate_new_ratings(
    player_a, 100, 1.0, 0.0
)

test("Player A after match 2", player_a, 147.24, tolerance=0.01)
test("Player C after match 2", player_c, 77.26, tolerance=0.01)


print("\n===== TEST 7: INVALID SCORES =====")

try:
    calculate_new_ratings(100, 100, 0.8, 0.8)
    print("FAIL: Invalid scores were accepted")
except ValueError:
    print("PASS: Scores that do not add up to 1 are rejected")
    passed_tests += 1
    total_tests += 1


print("\n===== FINAL RESULTS =====")
print(f"Passed: {passed_tests}/{total_tests}")

if passed_tests == total_tests:
    print("ALL TESTS PASSED!")
else:
    print("SOME TESTS FAILED.")


print("\n===== TEST 8: TOURNAMENT PROCESSING =====")

matches = [
    {
        "MatchID": 2,
        "MatchOrder": 2,
        "HomePlayer": "A",
        "RoadPlayer": "C",
        "HomePlayerScore": 1.0,
        "RoadPlayerScore": 0.0
    },
    {
        "MatchID": 1,
        "MatchOrder": 1,
        "HomePlayer": "A",
        "RoadPlayer": "B",
        "HomePlayerScore": 1.0,
        "RoadPlayerScore": 0.0
    }
]

processed, final_ratings = process_matches(matches)

# Check that matches were sorted correctly.
test(
    "Matches processed in MatchOrder",
    processed[0]["MatchID"],
    1
)

# Check that Player A's second match uses their updated rating.
test(
    "Player A's second match starts with updated rating",
    processed[1]["HomeRatingBefore"],
    processed[0]["HomeRatingAfter"]
)

# Check that Player B and C were tracked separately.
test(
    "Player B final rating",
    final_ratings["B"],
    processed[0]["RoadRatingAfter"]
)

test(
    "Player C final rating",
    final_ratings["C"],
    processed[1]["RoadRatingAfter"]
)

# Check that all three players have a final rating.
test(
    "Three players tracked",
    len(final_ratings),
    3
)

print("\n===== TEST 9: INTEGER ROUNDING =====")

test("Round 124.4", round_rating(124.4), 124)
test("Round 124.5", round_rating(124.5), 125)
test("Round 124.6", round_rating(124.6), 125)
test("Round 125.5", round_rating(125.5), 126)
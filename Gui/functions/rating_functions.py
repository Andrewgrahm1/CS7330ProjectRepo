from decimal import Decimal, ROUND_HALF_UP

def round_rating(rating):
    """Round a rating to the nearest integer."""
    return int(
        Decimal(str(rating)).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )

def get_k_factor(rating):
    """Return the K-factor based on a player's current rating."""

    if rating < 500:
        return 50
    elif rating <= 2000:
        return 20
    else:
        return 10


def calculate_expected_scores(home_rating, road_rating):
    """Calculate expected scores for both players."""

    home_expected = (
        1 / (1 + 10 ** ((road_rating - home_rating) / 400))
    ) + 0.01

    road_expected = (
        1 / (1 + 10 ** ((home_rating - road_rating) / 400))
    ) - 0.01

    # Apply the assignment's limits
    home_expected = min(home_expected, 1)
    road_expected = max(road_expected, 0)

    return home_expected, road_expected


def calculate_new_ratings(
    home_rating,
    road_rating,
    home_score,
    road_score
):
    """Calculate the new ratings after one match."""

    # Validate scores
    if not (0 <= home_score <= 1):
        raise ValueError("Home score must be between 0 and 1.")

    if not (0 <= road_score <= 1):
        raise ValueError("Road score must be between 0 and 1.")

    if abs(home_score + road_score - 1.0) > 0.000001:
        raise ValueError("The two scores must add up to 1.")

    # Calculate expected scores
    home_expected, road_expected = calculate_expected_scores(
        home_rating,
        road_rating
    )

    # Each player gets their own K-factor
    home_k = get_k_factor(home_rating)
    road_k = get_k_factor(road_rating)

    # Calculate new ratings
    new_home_rating = home_rating + home_k * (
        home_score - home_expected
    )

    new_road_rating = road_rating + road_k * (
        road_score - road_expected
    )

    return new_home_rating, new_road_rating



def process_matches(matches, starting_ratings=None):
    """
    Process matches in MatchOrder and track each player's rating.

    Ratings are rounded to integers after every match.

    Returns:
        processed_matches, final_ratings
    """

    if starting_ratings is None:
        starting_ratings = {}

    # Sort matches into the correct order.
    ordered_matches = sorted(
        matches,
        key=lambda match: match["MatchOrder"]
    )

    # Check that MatchOrder values are unique.
    orders = [match["MatchOrder"] for match in ordered_matches]

    if len(orders) != len(set(orders)):
        raise ValueError("Each match must have a unique MatchOrder.")

    # Copy the starting ratings.
    current_ratings = {
        player_id: int(rating)
        for player_id, rating in starting_ratings.items()
    }

    processed_matches = []

    for match in ordered_matches:

        home_id = match["HomePlayer"]
        road_id = match["RoadPlayer"]

        home_score = match["HomePlayerScore"]
        road_score = match["RoadPlayerScore"]

        if home_id == road_id:
            raise ValueError("A player cannot play against themselves.")

        if home_score is None or road_score is None:
            raise ValueError(
                f"Match {match['MatchID']} is missing a result."
            )

        # Get the players' current ratings.
        home_before = current_ratings.get(home_id, 100)
        road_before = current_ratings.get(road_id, 100)

        # Calculate the new ratings.
        home_calculated, road_calculated = calculate_new_ratings(
            home_before,
            road_before,
            float(home_score),
            float(road_score)
        )

        # Round immediately, before the next match.
        home_after = round_rating(home_calculated)
        road_after = round_rating(road_calculated)

        # Update the players' ratings.
        current_ratings[home_id] = home_after
        current_ratings[road_id] = road_after

        # Store the match and its rating changes.
        result = dict(match)

        result["HomeRatingBefore"] = home_before
        result["HomeRatingAfter"] = home_after
        result["RoadRatingBefore"] = road_before
        result["RoadRatingAfter"] = road_after

        processed_matches.append(result)

    return processed_matches, current_ratings


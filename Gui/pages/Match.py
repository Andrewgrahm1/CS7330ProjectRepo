
import streamlit as st
from datetime import date

from functions.tournament_functions import get_tournaments

from functions.match_functions import (
    add_match,
    get_tournament_matches,
    get_incomplete_matches,
    update_match_result
)


st.title("Match Management")
st.write("Add matches, update results, and view tournament matches.")


# Convert optional score inputs into numbers
def parse_score(score):
    score = score.strip()

    if score == "":
        return None

    try:
        value = float(score)

        if value < 0:
            raise ValueError("Scores cannot be negative.")

        return value

    except ValueError:
        raise ValueError("Scores must be valid non-negative numbers.")


# Retrieve tournaments
try:
    tournaments = get_tournaments()
except Exception as e:
    st.error(f"Could not retrieve tournaments: {e}")
    st.stop()


if not tournaments:
    st.info("There are no tournaments available. Create a tournament first.")
    st.stop()


# Display tournament name, dates, and match type in dropdowns
def tournament_label(tournament):
    return (
        f"{tournament['TournamentName']} "
        f"({tournament['StartDate']} - {tournament['EndDate']}) "
        f"- {tournament['MatchType']}"
    )


add_tab, update_tab, view_tab = st.tabs([
    "Add Match",
    "Update Match",
    "View Matches"
])


with add_tab:

    st.header("Add a New Match")

    with st.form("add_match_form"):

        tournament = st.selectbox(
            "Tournament",
            tournaments,
            format_func=tournament_label,
            key="add_tournament"
        )

        st.write(f"**Match Type:** {tournament['MatchType']}")

        st.divider()

        st.subheader("Players")

        col1, col2 = st.columns(2)

        with col1:
            home_player = st.text_input(
                "Home Player ID",
                max_chars=8
            )

        with col2:
            road_player = st.text_input(
                "Road Player ID",
                max_chars=8
            )

        match_date = st.date_input(
            "Match Date",
            value=date.today()
        )

        st.divider()

        st.subheader("Match Result")

        st.caption("Leave both scores blank if the match has not been resolved.")

        col1, col2 = st.columns(2)

        with col1:
            home_score = st.text_input("Home Player Score")

        with col2:
            road_score = st.text_input("Road Player Score")

        submitted = st.form_submit_button(
            "Add Match",
            use_container_width=True
        )

        if submitted:

            if not home_player or not road_player:
                st.error("Please enter both Player IDs.")

            elif home_player == road_player:
                st.error("A player cannot play against themselves.")

            else:
                try:
                    home_score_value = parse_score(home_score)
                    road_score_value = parse_score(road_score)

                    match_id = add_match(
                        tournament["TournamentID"],
                        home_player.strip(),
                        road_player.strip(),
                        match_date,
                        home_score_value,
                        road_score_value
                    )

                    st.success(f"Match added successfully! Match ID: {match_id}")

                except ValueError as e:
                    st.error(str(e))

                except Exception as e:
                    st.error(f"Could not add match: {e}")


with update_tab:

    st.header("Update an Existing Match")

    tournament = st.selectbox(
        "Select Tournament",
        tournaments,
        format_func=tournament_label,
        key="update_tournament"
    )

    try:
        incomplete_matches = get_incomplete_matches(
            tournament["TournamentID"]
        )

        if not incomplete_matches:
            st.info("There are no incomplete matches in this tournament.")

        else:

            def match_label(match):
                return (
                    f"Match {match['MatchOrder']}: "
                    f"{match['HomePlayerName']} vs. "
                    f"{match['RoadPlayerName']} "
                    f"({match['MatchDate']})"
                )

            selected_match = st.selectbox(
                "Select Incomplete Match",
                incomplete_matches,
                format_func=match_label,
                key="selected_incomplete_match"
            )

            st.divider()

            st.subheader("Enter Match Result")

            player_choice = st.selectbox(
                "Choose Player",
                [
                    selected_match["HomePlayerName"],
                    selected_match["RoadPlayerName"]
                ],
                key="result_player"
            )

            player_result = st.selectbox(
                "Select Result",
                ["Win", "Draw", "Lose"],
                key="player_result"
            )

            opponent = (
                selected_match["RoadPlayerName"]
                if player_choice == selected_match["HomePlayerName"]
                else selected_match["HomePlayerName"]
            )

            opponent_result = {
                "Win": "Lose",
                "Draw": "Draw",
                "Lose": "Win"
            }

            st.write(
                f"**{player_choice}:** {player_result}"
            )

            st.write(
                f"**{opponent}:** {opponent_result[player_result]}"
            )

            if st.button("Update Result", use_container_width=True):

                if player_choice == selected_match["HomePlayerName"]:
                    if player_result == "Win":
                        home_score, road_score = 1, 0
                    elif player_result == "Draw":
                        home_score, road_score = 0.5, 0.5
                    else:
                        home_score, road_score = 0, 1

                else:
                    if player_result == "Win":
                        home_score, road_score = 0, 1
                    elif player_result == "Draw":
                        home_score, road_score = 0.5, 0.5
                    else:
                        home_score, road_score = 1, 0

                update_match_result(
                    selected_match["MatchID"],
                    home_score,
                    road_score
                )

                st.success("Match result updated successfully!")

    except Exception as e:
        st.error(f"Could not retrieve or update match: {e}")


with view_tab:

    st.header("Tournament Matches")

    tournament = st.selectbox(
        "Select Tournament",
        tournaments,
        format_func=tournament_label,
        key="view_tournament"
    )

    if st.button("View Matches", use_container_width=True):

        try:
            matches = get_tournament_matches(
                tournament["TournamentID"]
            )

            if not matches:
                st.info("This tournament does not have any matches yet.")

            else:
                st.subheader("Match List")

                st.write(f"**Total Matches:** {len(matches)}")

                display_matches = [
                    {
                        "Order": match["MatchOrder"],
                        "Date": match["MatchDate"],
                        "Home Player": match["HomePlayer"],
                        "Home Score": match["HomePlayerScore"],
                        "Road Player": match["RoadPlayer"],
                        "Road Score": match["RoadPlayerScore"],
                        "Result": match["Result"]
                    }
                    for match in matches
                ]

                st.dataframe(
                    display_matches,
                    use_container_width=True,
                    hide_index=True
                )

        except Exception as e:
            st.error(f"Could not retrieve tournament matches: {e}")

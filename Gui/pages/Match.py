import streamlit as st
from datetime import date
from functions.tournament_functions import get_tournaments
from functions.query_functions import get_head_to_head_matches
from functions.match_functions import (
    add_match,
    get_tournament_matches,
    get_incomplete_matches,
    update_match_result
)

st.title("Match Management")
st.write("Add matches, update results, and view tournament matches.")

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

try:
    tournaments = get_tournaments()
except Exception as e:
    st.error(f"Could not retrieve tournaments: {e}")
    st.stop()

if not tournaments:
    st.info("There are no tournaments available. Create a tournament first.")
    st.stop()

def tournament_label(tournament):
    return (
        f"{tournament['TournamentName']} "
        f"({tournament['StartDate']} - {tournament['EndDate']}) "
        f"- {tournament['MatchType']}"
    )

def show_tournament_match_table(matches):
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
        width="stretch",
        hide_index=True
    )

view_tab, head_to_head_tab, add_tab, update_tab = st.tabs([
    "View Matches",
    "View Head to Head",
    "Add Match",
    "Update Match",
])

with add_tab:

    st.header("Add a New Match")

    add_tournament = st.selectbox(
        "Tournament",
        tournaments,
        format_func=tournament_label,
        key="add_tournament",
    )
    add_tournament_id = add_tournament["TournamentID"]
    tournament_start = add_tournament["StartDate"]
    tournament_end = add_tournament["EndDate"]
    st.write(f"**Match Type:** {add_tournament['MatchType']}")

    draft_id = st.session_state.get("match_draft_id", 0)
    if st.session_state.get("saved_match_draft") == draft_id:
        st.success("Match added successfully!")
        if st.button("Start New Match", width="stretch"):
            st.session_state["match_draft_id"] = draft_id + 1
            st.rerun()
    else:
        with st.form(f"add_match_form_{draft_id}"):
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
                value=min(max(date.today(), tournament_start), tournament_end),
                min_value=tournament_start,
                max_value=tournament_end,
                key=f"add_match_date_{add_tournament_id}_{draft_id}",
                help=f"Choose a date from {tournament_start} through {tournament_end}.",
            )

            st.divider()

            st.subheader("Match Result")

            st.caption("Leave both scores blank if the match is not complete.")

            col1, col2 = st.columns(2)

            with col1:
                home_score = st.text_input("Home Player Score")

            with col2:
                road_score = st.text_input("Road Player Score")

            submitted = st.form_submit_button(
                "Add Match",
                width="stretch"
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

                        add_match(
                            add_tournament_id,
                            home_player.strip(),
                            road_player.strip(),
                            match_date,
                            home_score_value,
                            road_score_value,
                        )

                        st.session_state["saved_match_draft"] = draft_id
                        st.rerun()

                    except ValueError as e:
                        st.error(str(e))

                    except Exception as e:
                        st.error(f"Could not add match: {e}")

    st.subheader("Tournament Schedule")
    try:
        schedule = get_tournament_matches(add_tournament_id)
    except Exception as error:
        st.error(f"Could not load the tournament schedule: {error}")
    else:
        if schedule:
            show_tournament_match_table(schedule)
        else:
            st.info("No matches have been scheduled for this tournament.")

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

            if st.button("Update Result", width="stretch"):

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

    if st.button("View Matches", width="stretch"):

        try:
            matches = get_tournament_matches(
                tournament["TournamentID"]
            )

            if not matches:
                st.info("This tournament does not have any matches yet.")

            else:
                st.subheader("Match List")

                st.write(f"**Total Matches:** {len(matches)}")

                show_tournament_match_table(matches)

        except Exception as e:
            st.error(f"Could not retrieve tournament matches: {e}")

with head_to_head_tab:
    st.header("Head-to-Head Match Search")
    st.write("Enter one Player ID for all their matches, or two IDs for head-to-head matches.")

    col1, col2 = st.columns(2)

    with col1:
        player1_id = st.text_input(
            "Player 1 ID",
            max_chars=8,
            key="head_to_head_player1"
        )

    with col2:
        player2_id = st.text_input(
            "Player 2 ID",
            max_chars=8,
            key="head_to_head_player2"
        )

    if st.button("Search Matches", width="stretch"):
        invalid_fields = [
            label
            for label, player_id in (("Player 1", player1_id), ("Player 2", player2_id))
            if player_id and (len(player_id) != 8 or not (player_id.isascii() and player_id.isdigit()))
        ]
        if not (player1_id or player2_id):
            st.warning("Enter at least one Player ID.")

        elif invalid_fields:
            st.error(f"Enter a valid 8-digit ID for {' and '.join(invalid_fields)}.")

        elif player1_id == player2_id:
            st.error("Please enter two different Player IDs.")

        else:
            try:
                matches = get_head_to_head_matches(
                    player1_id or None,
                    player2_id or None
                )

                if matches:

                    st.subheader("Match History")

                    first_match = matches[0]
                    names = {
                        first_match["HomePlayerID"]: first_match["HomePlayer"],
                        first_match["RoadPlayerID"]: first_match["RoadPlayer"],
                    }
                    if player1_id and player2_id:
                        st.write(f"**{names[player1_id]} vs. {names[player2_id]}**")
                    else:
                        st.write(f'**{names[player1_id or player2_id]}**')

                    completed = sum(
                        1 for m in matches
                        if m["Result"] != "Incomplete"
                    )

                    incomplete = len(matches) - completed
                    col1, col2, col3 = st.columns(3)
                    col1.metric("Total Matches", len(matches))
                    col2.metric("Completed", completed)
                    col3.metric("Incomplete", incomplete)

                    display_matches = [
                        {
                            "Date": m["MatchDate"],
                            "Tournament": m["TournamentName"],
                            "Match Type": m["MatchType"],
                            "Home Player ID": m["HomePlayerID"],
                            "Home Player": m["HomePlayer"],
                            "Road Player ID": m["RoadPlayerID"],
                            "Road Player": m["RoadPlayer"],
                            "Result": m["Result"]
                        }
                        for m in matches
                    ]

                    st.dataframe(
                        display_matches,
                        width="stretch",
                        hide_index=True
                    )

                else:
                    if player1_id and player2_id:
                        st.info("No matches found between these two players.")
                    else:
                        st.info("No matches found for this player.")

            except ValueError as error:
                st.error(str(error))
            except Exception as e:
                st.error(f"Could not retrieve matches: {e}")
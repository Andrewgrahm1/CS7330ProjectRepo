import streamlit as st 
import pandas as pd
from functions.helper_functions import display_state
from functions.player_functions import get_player
from functions.query_functions import (
    get_player_ratings,
    get_player_match_statistics,
    get_player_rating_history,
    get_head_to_head_matches
)

st.title("Database Queries")
st.write("Search for players and head-to-head matches.")

player_tab, match_tab = st.tabs([
    "Player Search",
    "Head to Head Matches"
])

with player_tab:
    st.header("Player Search")
    st.write("Search using a Player ID, name, or both.")

    col1, col2 = st.columns(2)

    with col1:
        player_id = st.text_input("Player ID", max_chars=8)

    with col2:
        player_name = st.text_input("Player Name (First and Last)")

    if st.button("Search Player", width="stretch"):
        st.session_state["player_search_results"] = []

        if not player_id and not player_name.strip():
            st.warning("Please enter a Player ID or Player Name.")

        elif player_id and (not player_id.isdigit() or len(player_id) != 8):
            st.error("Player ID must contain exactly 8 digits.")

        else:
            try:
                results = get_player(
                    player_id=player_id or None,
                    player_name=player_name.strip() or None
                )

                unique_players = {}

                for player in results:
                    unique_players[player["ID"]] = player

                st.session_state["player_search_results"] = list(
                    unique_players.values()
                )

                if not results:
                    st.warning("No matching players found.")

            except Exception as e:
                st.error(f"Database error: {e}")

    player_results = st.session_state.get("player_search_results", [])

    if player_results:
        if len(player_results) > 1:
            st.subheader("Matching Players")

            selected_player_id = st.selectbox(
                "Select the correct player",
                options=[p["ID"] for p in player_results],
                format_func=lambda pid: next(
                    f'{p["FirstName"]} {p["LastName"]} ({p["ID"]})'
                    for p in player_results if p["ID"] == pid
                )
            )
        else:
            selected_player_id = player_results[0]["ID"]

        try:
            players = get_player(player_id=selected_player_id)
        except Exception as e:
            players = []
            st.error(f"Could not retrieve player information: {e}")

        if players:
            player = players[0]

            st.success("Player found!")
            st.divider()

            st.subheader("Player Information")

            col1, col2 = st.columns(2)

            with col1:
                st.write(f'**Player ID:** {player["ID"]}')
                st.write(f'**First Name:** {player["FirstName"]}')
                st.write(f'**Last Name:** {player["LastName"]}')

            with col2:
                st.write(f'**Gender:** {player["Gender"]}')
                st.write(f'**Birthday:** {player["Birthday"]}')

            st.subheader("Registration History")

            registrations = [
                {
                    "Year": p["Year"],
                    "City": p["City"],
                    "State": display_state(p["State"])
                }
                for p in players
            ]

            st.dataframe(
                registrations,
                width="stretch",
                hide_index=True
            )

            st.divider()

            st.subheader("Player Ratings")

            try:
                ratings = get_player_ratings(selected_player_id)

                if ratings:
                    st.dataframe(
                        ratings,
                        width="stretch",
                        hide_index=True
                    )
                else:
                    st.info("No player ratings available.")

            except Exception as e:
                st.error(f"Could not retrieve player ratings: {e}")

            st.divider()

            st.subheader("Match Statistics")

            try:
                stats = get_player_match_statistics(selected_player_id)

                col1, col2, col3 = st.columns(3)

                col1.metric("Total Matches", stats["TotalMatches"])
                col2.metric("Completed", stats["CompletedMatches"])
                col3.metric("Incomplete", stats["IncompleteMatches"])

                col1, col2, col3 = st.columns(3)

                col1.metric("Wins", stats["Wins"])
                col2.metric("Ties", stats["Ties"])
                col3.metric("Losses", stats["Losses"])

            except Exception as e:
                st.error(f"Could not retrieve match statistics: {e}")

            st.divider()

            st.subheader("Historical Ratings")

            try:
                history = get_player_rating_history(selected_player_id)

                if history:

                    history_df = pd.DataFrame(history)

                    chart_df = history_df.copy()
                    chart_df["Month"] = pd.to_datetime(
                        chart_df["Month"],
                        format="%B %Y"
                    )
                    chart_df = chart_df.sort_values("Month").set_index("Month")

                    st.line_chart(chart_df)

                    st.write("Monthly Rating History")

                    st.dataframe(
                        history_df,
                        width="stretch",
                        hide_index=True
                    )

                else:
                    st.info("No historical rating information available.")

            except Exception as e:
                st.error(f"Could not retrieve historical ratings: {e}")

with match_tab:
    st.header("Head-to-Head Match Search")
    st.write("Find all matches played between two players.")

    col1, col2 = st.columns(2)

    with col1:
        player1_id = st.text_input(
            "First Player ID",
            max_chars=8,
            key="head_to_head_player1"
        )

    with col2:
        player2_id = st.text_input(
            "Second Player ID",
            max_chars=8,
            key="head_to_head_player2"
        )

    if st.button("Search Matches", width="stretch"):
        if not player1_id or not player2_id:
            st.warning("Please enter both Player IDs.")

        elif (
            not player1_id.isdigit()
            or len(player1_id) != 8
            or not player2_id.isdigit()
            or len(player2_id) != 8
        ):
            st.error("Both Player IDs must contain exactly 8 digits.")

        elif player1_id == player2_id:
            st.error("Please enter two different Player IDs.")

        else:
            try:
                matches = get_head_to_head_matches(
                    player1_id,
                    player2_id
                )

                if matches:

                    st.subheader("Match History")

                    player1_name = next(
                        (
                            m["HomePlayer"]
                            for m in matches
                            if m["HomePlayerID"] == player1_id
                        ),
                        next(
                            (
                                m["RoadPlayer"]
                                for m in matches
                                if m["RoadPlayerID"] == player1_id
                            ),
                            player1_id
                        )
                    )

                    player2_name = next(
                        (
                            m["HomePlayer"]
                            for m in matches
                            if m["HomePlayerID"] == player2_id
                        ),
                        next(
                            (
                                m["RoadPlayer"]
                                for m in matches
                                if m["RoadPlayerID"] == player2_id
                            ),
                            player2_id
                        )
                    )

                    st.write(f"**{player1_name} vs. {player2_name}**")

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
                            "Home Player": m["HomePlayer"],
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
                    st.info("No matches found between these two players.")

            except Exception as e:
                st.error(f"Could not retrieve matches: {e}")
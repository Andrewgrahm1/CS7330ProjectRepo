import streamlit as st
from functions.player_functions import get_player
from functions.query_functions import (
    search_tournaments,
    get_tournament_matches,
    get_tournament_standings,
    get_tournament_names,
    get_tournament_locations
)

st.title("Database Queries")
st.write("Search for players, matches, and tournaments.")

player_tab, match_tab, tournament_tab = st.tabs([
    "Player Search",
    "Head to Head Matches",
    "Tournament Search"
])

with player_tab:
    st.header("Player Search")
    st.write("Search using a Player ID, name, or both.")

    col1, col2 = st.columns(2)

    with col1:
        player_id = st.text_input("Player ID", max_chars=8)

    with col2:
        player_name = st.text_input("Player Name")

    if st.button("Search Player", use_container_width=True):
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

                # Remove duplicate entries caused by registration history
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

    # Display search results after the search button is clicked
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

        # Retrieve the selected player's complete registration history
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
                    "State": p["State"]
                }
                for p in players
            ]

            st.dataframe(
                registrations,
                use_container_width=True,
                hide_index=True
            )

    st.divider()
    st.subheader("Player Ratings")
    st.info("Current ratings will be implemented next.")

    st.subheader("Match Statistics")
    st.info("Match statistics will be implemented next.")

    st.subheader("Historical Ratings")
    st.info("Monthly historical ratings will be implemented later.")


with match_tab:
    st.header("Head-to-Head Match Search")
    st.write("Find all matches played between two players.")

    col1, col2 = st.columns(2)

    with col1:
        player1_id = st.text_input("First Player ID")

    with col2:
        player2_id = st.text_input("Second Player ID")

    if st.button("Search Matches", use_container_width=True):
        if not player1_id or not player2_id:
            st.warning("Please enter both Player IDs.")

        elif player1_id == player2_id:
            st.error("Please enter two different Player IDs.")

        else:
            st.info("Head-to-head matches will be retrieved from the database.")

    st.divider()
    st.subheader("Match History")

    st.write(
        "All matches between these players will appear here in chronological order."
    )
    st.write("Matches without results will also be included.")


with tournament_tab:
    st.header("Tournament Search")
    st.write("Search for tournaments using their identifying information.")

    # Retrieve available tournament names for autocomplete
    try:
        tournament_names = get_tournament_names()
    except Exception as e:
        tournament_names = []
        st.error(f"Could not retrieve tournament names: {e}")

    tournament_name = st.selectbox(
        "Tournament Name",
        options=tournament_names,
        index=None,
        placeholder="Start typing a tournament name...",
        help="Search for a tournament by typing its name."
    )

    # Retrieve available cities and states for autocomplete
    try:
        tournament_cities, tournament_states = get_tournament_locations()
    except Exception as e:
        tournament_cities, tournament_states = [], []
        st.error(f"Could not retrieve tournament locations: {e}")

    col1, col2 = st.columns(2)

    with col1:
        city = st.selectbox(
            "City",
            options=tournament_cities,
            index=None,
            placeholder="Start typing a city..."
        )

    with col2:
        state = st.selectbox(
            "State",
            options=tournament_states,
            index=None,
            placeholder="Start typing a state..."
        )

    show_matches = st.checkbox("Display Tournament Matches")
    show_standings = st.checkbox("Display Tournament Standings")

    if st.button("Search Tournaments", use_container_width=True):
        st.session_state["tournament_results"] = []

        if not tournament_name and not city and not state:
            st.warning("Please enter at least one search criterion.")

        else:
            try:
                results = search_tournaments(
                    tournament_name=tournament_name,
                    city=city,
                    state=state
                )

                st.session_state["tournament_results"] = results

                if not results:
                    st.warning("No matching tournaments found.")

            except Exception as e:
                st.error(f"Database error: {e}")

    tournament_results = st.session_state.get("tournament_results", [])

    if tournament_results:
        st.subheader("Matching Tournaments")

        if len(tournament_results) > 1:
            selected_tournament_id = st.selectbox(
                "Select Tournament",
                options=[t["TournamentID"] for t in tournament_results],
                format_func=lambda tid: next(
                    f'{t["TournamentName"]} - {t["StartDate"]} - '
                    f'{t["City"]}, {t["State"]}'
                    for t in tournament_results if t["TournamentID"] == tid
                )
            )
        else:
            selected_tournament_id = tournament_results[0]["TournamentID"]

        tournament = next(
            t for t in tournament_results
            if t["TournamentID"] == selected_tournament_id
        )

        st.subheader(tournament["TournamentName"])

        col1, col2 = st.columns(2)

        with col1:
            st.write(f'**Start Date:** {tournament["StartDate"]}')
            st.write(f'**End Date:** {tournament["EndDate"]}')
            st.write(f'**Location:** {tournament["City"]}, {tournament["State"]}')

        with col2:
            st.write(f'**Match Type:** {tournament["MatchType"]}')

        st.divider()

        st.subheader("Player Restrictions")

        gender_restriction = {
            "M": "Male",
            "F": "Female"
        }.get(tournament["GenderRestriction"], "None")

        col1, col2 = st.columns(2)

        with col1:
            st.write(
                f'**Minimum Age:** '
                f'{tournament["Lower_Age"] or "None"}'
            )

            st.write(
                f'**Maximum Age:** '
                f'{tournament["Upper_Age"] or "None"}'
            )

        with col2:
            st.write(
                f'**Gender Restriction:** {gender_restriction}'
            )

            st.write(
                f'**State Restriction:** '
                f'{tournament["StateRestriction"] or "None"}'
            )

        st.divider()

        # Only retrieve matches after a tournament has been selected
        if show_matches:
            st.subheader("Tournament Matches")

            try:
                matches = get_tournament_matches(selected_tournament_id)

                if matches:
                    display_matches = [
                        {
                            "Match Order": match["MatchOrder"],
                            "Date": match["MatchDate"],
                            "Home Player": match["HomePlayerName"],
                            "Home Score": match["HomePlayerScore"],
                            "Road Player": match["RoadPlayerName"],
                            "Road Score": match["RoadPlayerScore"]
                        }
                        for match in matches
                    ]

                    st.dataframe(
                        display_matches,
                        use_container_width=True,
                        hide_index=True
                    )
                else:
                    st.info("This tournament has no matches yet.")

            except Exception as e:
                st.error(f"Could not retrieve matches: {e}")

        # Only retrieve standings after a tournament has been selected
        if show_standings:
            st.subheader("Tournament Standings")

            try:
                standings = get_tournament_standings(selected_tournament_id)

                if standings:
                    st.dataframe(
                        standings,
                        use_container_width=True,
                        hide_index=True
                    )
                else:
                    st.info("No standings available yet.")

            except Exception as e:
                st.error(f"Could not retrieve standings: {e}")

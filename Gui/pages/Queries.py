import streamlit as st 
from functions.player_functions import get_player
from functions.query_functions import (
    search_tournaments,
    get_tournament_matches,
    get_tournament_standings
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

        if not player_id and not player_name.strip():
            st.warning("Please enter a Player ID or Player Name.")

        elif player_id and (not player_id.isdigit() or len(player_id) != 8):
            st.error("Player ID must contain exactly 8 digits.")

        else:
            try:
                results = get_player(
                    player_id=player_id if player_id else None,
                    player_name=player_name.strip() if player_name.strip() else None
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
    results = st.session_state.get("player_search_results", [])

    if results:

        if len(results) > 1:

            st.subheader("Matching Players")

            selected_id = st.selectbox(
                "Select the correct player",
                options=[p["ID"] for p in results],
                format_func=lambda pid: next(
                    f'{p["FirstName"]} {p["LastName"]} ({p["ID"]})'
                    for p in results if p["ID"] == pid
                )
            )

        else:
            selected_id = results[0]["ID"]

        # Retrieve the selected player's complete registration history
        players = get_player(player_id=selected_id)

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

    tournament_name = st.text_input("Tournament Name")

    col1, col2 = st.columns(2)

    with col1:
        city = st.text_input("City")

    with col2:
        state = st.text_input("State")

    show_matches = st.checkbox("Display Tournament Matches")
    show_standings = st.checkbox("Display Tournament Standings")

    if st.button("Search Tournaments", use_container_width=True):

        if not tournament_name and not city and not state:
            st.warning("Please enter at least one search criterion.")

        else:
            try:
                results = search_tournaments(
                    tournament_name=tournament_name.strip() or None,
                    city=city.strip() or None,
                    state=state.strip() or None
                )

                st.session_state["tournament_results"] = results

                if not results:
                    st.warning("No matching tournaments found.")

            except Exception as e:
                st.error(f"Database error: {e}")

    results = st.session_state.get("tournament_results", [])

    if results:

        st.subheader("Matching Tournaments")

        if len(results) > 1:

            selected_id = st.selectbox(
                "Select Tournament",
                options=[t["TournamentID"] for t in results],
                format_func=lambda tid: next(
                    f'{t["TournamentName"]} - {t["StartDate"]} - '
                    f'{t["City"]}, {t["State"]}'
                    for t in results if t["TournamentID"] == tid
                )
            )

        else:
            selected_id = results[0]["TournamentID"]

        tournament = next(
            t for t in results if t["TournamentID"] == selected_id
        )

        st.subheader(tournament["TournamentName"])

        col1, col2 = st.columns(2)

        with col1:
            st.write(f'**Start Date:** {tournament["StartDate"]}')
            st.write(f'**End Date:** {tournament["EndDate"]}')
            st.write(f'**Location:** {tournament["City"]}, {tournament["State"]}')

        with col2:
            st.write(f'**Match Type:** {tournament["MatchType"]}')
            st.write(f'**Minimum Age:** {tournament["Lower_Age"]}')
            st.write(f'**Maximum Age:** {tournament["Upper_Age"]}')

        st.divider()

        
    if show_matches:

        st.subheader("Tournament Matches")

        try:
            matches = get_tournament_matches(selected_id)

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


    if show_standings:
        st.subheader("Tournament Standings")

        try:
            standings = get_tournament_standings(selected_id)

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

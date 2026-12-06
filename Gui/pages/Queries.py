import streamlit as st 

st.title("Database Queries")
st.write("Search for players, matches, and tournaments.")

player_tab, match_tab, tournament_tab = st.tabs([
    "Player Search",
    "Head to Head Matches",
    "Tournament Search"
])

with player_tab:

    st.header("Player Search")

    st.write("Search for a player using their name, ID, or both.")

    col1, col2 = st.columns(2)

    with col1:
        player_id = st.text_input("Player ID")

    with col2:
        player_name = st.text_input("Player Name")

    if st.button("Search Player", use_container_width=True):

        if not player_id and not player_name:
            st.warning("Please enter a Player ID or Player Name.")

        else:
            st.info("Player information will be retrieved from the database.")

    st.divider()

    st.subheader("Player Information")

    st.write("Player personal information will appear here.")

    st.subheader("Player Ratings")

    st.write("Current ratings for all match types will appear here.")

    st.subheader("Match Statistics")

    st.write("Total matches, including matches without results, will appear here.")

    st.subheader("Historical Ratings")

    st.write(
        "Monthly historical ratings, recorded on the first day of each month "
        "since the player's registration, will appear here."
    )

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

    st.write(
        "Search for tournaments using their identifying information."
    )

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
            st.info("Matching tournaments will be retrieved from the database.")

    st.divider()

    if show_matches:

        st.subheader("Tournament Matches")

        st.write(
            "All tournament matches will appear here in the order they were entered."
        )

        st.write("Matches without results will also be included.")

    if show_standings:

        st.subheader("Tournament Standings")

        st.write(
            "Players will be ranked by their tournament points, "
            "with current rating used as the tiebreaker."
        )

        st.write("Wins, ties, losses, and total points will appear here.")

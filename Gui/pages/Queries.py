import streamlit as st
from functions.query_functions import get_head_to_head_matches

st.title("Database Queries")
st.write("Search for head-to-head matches.")

(match_tab,) = st.tabs(["Head to Head Matches"])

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
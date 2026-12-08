import streamlit as st
from functions.query_functions import get_head_to_head_matches

st.title("Database Queries")
st.write("Search match history by player.")

(match_tab,) = st.tabs(["Head to Head Matches"])

with match_tab:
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
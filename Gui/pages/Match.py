import streamlit as st

st.title("Match Management")
st.write("Add Matches, update results, and view tournament matches")

add_tab, update_tab, view_tab = st.tabs([
    "Add Match",
    "Update Match",
    "View Matches"
])

with add_tab:
    st.header("Add a New Match")

    with st.form("add_match_form"):

        tournament_id = st.text_input("Tournament ID")

        match_type = st.selectbox(
            "Match Type",
            ["Blitz","Rapid","Classical"]
        )

        st.divider()

        st.subheader("Players")

        col1, col2 = st.columns(2)

        with col1:
            player1_id = st.text_input("Player 1 ID")

        with col2:
            player2_id = st.text_input("Player 2 ID")

        st.divider()

        st.subheader("Match Result")

        result = st.selectbox(
            "Result",
            [
                "Not Entered",
                "Player 1 Wins",
                "Draw",
                "Player 2 Wins"
            ]
        )

        submitted = st.form_submit_button(
            "Add Match",
            use_container_width=True
        )

        if submitted:

            if not tournament_id:
                st.error("Please enter a Tournament ID.")

            elif not player1_id or not player2_id:
                st.error("Please enter both Player IDs.")

            elif player1_id == player2_id:
                st.error("A player cannot play against themselves.")

            else:
                st.success("Match information is ready to be submitted.")
                st.info("Database functionality will be connected later.")

    with update_tab:

        st.header("Update an Existing Match")

        st.write("Enter the match identifier and select the result.")

        with st.form("update_match_form"):

            match_id = st.text_input("Match ID")

            result = st.selectbox(
                "Match Result",
                [
                    "Player 1 Wins",
                    "Draw",
                    "Player 2 Wins"
                ]
            )

            submitted = st.form_submit_button(
                "Update Results",
                use_container_width=True
            )

            if submitted:

                if not match_id:
                    st.error("Please enter a match ID")

                else:
                    st.success("Match result is ready to be updated.")
                    st.info("Database functionality will be connected later.")

    with view_tab:

        st.header("Tournament Matches")

        tournament_id = st.text_input(
            "Tournament ID",
            key="view_tournament_id"
        )

        if st.button("View Matches"):

            if not tournament_id:
                st.warning("Please enter a Tournament ID.")

            else:
                st.info("Tournament matches will be retrieved from the database.")

        st.divider()

        st.subheader("Match List")

        st.write("Matches will appear here in the order they were entered.")

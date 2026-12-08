import streamlit as st

st.title("Ratings Management")
st.write("Calculate and update player ratings for tournaments.")

rate_tab, results_tab = st.tabs([
    "Rating Tournament",
    "Rating Results"
])

with rate_tab:

    st.header("Rate a Tournament")
    st.write("Select a tournament to calculate its player rating changes.")

    tournament_id = st.text_input("Tournament ID")

    if st.button("Check Tournament", use_container_width=True):
        if not tournament_id:
            st.error("Please enter a Tournament ID.")
        else:
            st.success("Tournament selected.")
            st.info("The database will check whether all matches have results.")

    st.divider()

    st.subheader("Incomplete Matches")

    st.write(
        "If the tournament contains matches without results, "
        "choose how you would like to handle them."
    )

    incomplete_action = st.radio(
        "How would you like to proceed?",
        [
            "Enter missing match results",
            "Remove incomplete matches"
        ]
    )

    if incomplete_action == "Enter missing match results":

        st.info(
            "Incomplete matches will be displayed here so their results "
            "can be entered."
        )

    else:

        st.warning(
            "Incomplete matches will be removed before rating the tournament."
        )

    st.divider()

    if st.button("Rate Tournament", use_container_width=True):

        if not tournament_id:
            st.error("Please enter a Tournament ID.")

        else:
            st.info(
                "Rating calculations will be connected to the database later."
            )


with results_tab:
    st.header("Rating Results")

    st.write(
        "View the rating changes for players after each match."
    )

    search_tournament = st.text_input(
        "Tournament ID",
        key="results_tournament_id"
    )

    if st.button("View Rating Results"):

        if not search_tournament:
            st.warning("Please enter a Tournament ID.")

        else:
            st.info(
                "Rating results will be retrieved from the database."
            )

    st.divider()

    st.subheader("Match-by-Match Rating Changes")

    st.write(
        "The rating progression for each player will appear here."
    )

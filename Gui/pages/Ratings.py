import streamlit as st

from database import connect_db
from functions.tournament_functions import get_tournaments
from functions.rating_database import (
    preview_tournament_ratings,
    rate_tournament
)


st.title("Tournament Ratings")

st.write(
    "Select a tournament to preview and update player ratings."
)


# Retrieve tournaments
conn = connect_db()

try:
    tournaments = get_tournaments()

    if not tournaments:
        st.warning("No tournaments found.")

    else:
        # Create tournament selection options
        tournament_options = {
            f"{t['TournamentName']} - {t['StartDate']} (ID: {t['TournamentID']})":
                t["TournamentID"]
            for t in tournaments
        }

        selected_name = st.selectbox(
            "Select Tournament",
            list(tournament_options.keys())
        )

        tournament_id = tournament_options[selected_name]

        # Preview ratings
        if st.button("Preview Ratings", use_container_width=True):

            try:
                preview = preview_tournament_ratings(
                    conn,
                    tournament_id
                )

                st.session_state["rating_preview"] = preview
                st.session_state["rating_tournament_id"] = tournament_id

            except Exception as e:
                st.error(str(e))

        # Display preview
        preview = st.session_state.get("rating_preview")

        if (
            preview is not None
            and st.session_state.get("rating_tournament_id") == tournament_id
        ):

            st.subheader("Rating Preview")

            for match in preview["matches"]:

                st.write(
                    f"**{match['TournamentName']} — "
                    f"Match {match['MatchID']}**"
                )

                col1, col2 = st.columns(2)

                with col1:
                    st.write(
                        f"{match['HomePlayerName']}: "
                        f"{match['HomeRatingBefore']} → "
                        f"**{match['HomeRatingAfter']}**"
                    )

                with col2:
                    st.write(
                        f"{match['RoadPlayerName']}: "
                        f"{match['RoadRatingBefore']} → "
                        f"**{match['RoadRatingAfter']}**"
                    )


            # Confirm rating update
            if st.button(
                "Confirm and Save Ratings",
                type="primary",
                use_container_width=True
            ):

                try:
                    result = rate_tournament(
                        conn,
                        tournament_id
                    )

                    st.success("Ratings successfully updated!")

                    st.session_state.pop("rating_preview", None)
                    st.session_state.pop("rating_tournament_id", None)

                    st.rerun()

                except Exception as e:
                    st.error(f"Could not update ratings: {e}")

finally:
    conn.close()

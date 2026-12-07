import streamlit as st
import pandas as pd
from datetime import date
from functions.helper_functions import US_STATE_CODES, display_state, normalize_state
from functions.player_functions import (
    register_player,
    register_existing_player,
    get_player,
    update_registration_location,
)

from functions.query_functions import (
    get_player_ratings,
    get_player_match_statistics,
    get_player_rating_history,
)

US_STATES = list(US_STATE_CODES)

st.title("Player Management")
st.write("View and manage player registration information.")

player_tab, new_player_tab, reregister_tab, registration_tab = st.tabs([
    "Player Search",
    "Register New Player",
    "Re-register",
    "Previous Registration",
])

with player_tab:
    st.header("Player Search")
    st.write("Please enter the player you want to view.")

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

                    # Display historical rating chart
                    chart_df = history_df.copy()
                    chart_df["Month"] = pd.to_datetime(
                        chart_df["Month"],
                        format="%B %Y"
                    )
                    chart_df = chart_df.sort_values("Month").set_index("Month")

                    st.line_chart(chart_df)

                    # Display historical rating table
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

with new_player_tab:
    st.header("Register a New Player")
    st.write("Please enter the player's personal information below.")

    with st.form("new_player_form"):

        col1, col2 = st.columns(2)

        with col1:
            player_id = st.text_input(
                "Player ID",
                max_chars=8,
                help="Enter the player's 8-digit ID"
            )

            first_name = st.text_input("First Name")

            gender = st.selectbox(
                "Gender",
                ["Select Gender", "Male", "Female", "Other"]
            )

        with col2:
            birthdate = st.date_input(
                "Date of Birth",
                value=date(2000, 1, 1),
                min_value=date(1900, 1, 1),
                max_value=date.today()
            )

            last_name = st.text_input("Last Name")

        st.divider()

        st.subheader("Registration Information")

        col3, col4 = st.columns(2)

        with col3:
            registration_year = st.number_input(
                "Registration Year",
                min_value=1900,
                max_value=2100,
                value=date.today().year,
                step=1
            )

            city = st.text_input("City")

        with col4:
            state = st.selectbox("State", US_STATES)

        submitted = st.form_submit_button(
            "Register Player",
            width="stretch"
        )

    if submitted:
        if not player_id.isdigit() or len(player_id) != 8:
            st.error("Player ID must contain exactly 8 digits.")

        elif not first_name.strip() or not last_name.strip():
            st.error("Please enter the player's first and last name.")

        elif gender == "Select Gender":
            st.error("Please select a gender.")

        elif gender == "Other":
            st.error("The database currently supports only Male or Female.")

        elif not city.strip() or not state.strip():
            st.error("Please enter the registration city and state.")

        else:
            try:
                register_player(
                    player_id,
                    first_name.strip(),
                    last_name.strip(),
                    "M" if gender == "Male" else "F",
                    birthdate,
                    registration_year,
                    city.strip(),
                    state.strip()
                )

                st.success("Player registered successfully!")

            except ValueError as e:
                st.error(str(e))

            except Exception as e:
                st.error(f"Database error: {e}")

with registration_tab:
    st.header("Add Previous Registration")

    st.write(
        "Enter registration information for a player "
        "who was already been registered in a previous year."
    )

    with st.form("previous_registration_form"):

        player_id = st.text_input(
            "Existing Player ID",
            max_chars=8
        )

        st.divider()

        col1, col2 = st.columns(2)

        with col1:
            registration_year = st.number_input(
                "Registration Year",
                min_value=1900,
                max_value=2100,
                value=date.today().year - 1,
                step=1
            )

        with col2:
            city = st.text_input("Registration City")
            state = st.selectbox("Registration State", US_STATES)

        submitted = st.form_submit_button(
            "Add Previous Registration",
            width="stretch"
        )

    if submitted:
        if not player_id.isdigit() or len(player_id) != 8:
            st.error("Please enter a valid 8-digit Player ID.")

        elif not city.strip() or not state.strip():
            st.error("Please enter the registration city and state.")

        else:
            try:
                register_existing_player(
                    player_id,
                    registration_year,
                    city.strip(),
                    state.strip()
                )

                st.success("Previous registration added successfully!")

            except ValueError as e:
                st.error(str(e))

            except Exception as e:
                st.error(f"Database error: {e}")

with reregister_tab:
    st.header("Re-register Player")
    st.write("Please enter the player's information you want to re-register.")
    lookup_id = st.text_input("Player ID", max_chars=8, key="reregister_player_id").strip()

    if st.button("Look Up Registrations"):
        st.session_state.pop("reregister_lookup", None)

        if len(lookup_id) != 8 or not (lookup_id.isascii() and lookup_id.isdigit()):
            st.error("Player ID must contain exactly 8 digits.")
        else:
            try:
                player_rows = get_player(player_id=lookup_id)
            except Exception:
                st.error("Could not load registrations. Please try again.")
            else:
                if not player_rows:
                    st.warning("No player was found with that ID.")
                else:
                    st.session_state["reregister_lookup"] = (lookup_id, player_rows)

    lookup = st.session_state.get("reregister_lookup")

    if lookup and lookup[0] == lookup_id:
        player_rows = lookup[1]
        player = player_rows[0]
        st.write(f"{player['FirstName']} {player['LastName']}")
        registrations = {
            row["Year"]: row for row in player_rows if row["Year"] is not None
        }

        if not registrations:
            st.info("This player has no annual registrations.")
        else:
            years = sorted(registrations, reverse=True)
            current_year = str(date.today().year)
            selected_year = st.selectbox(
                "Registration Year",
                years,
                index=years.index(current_year) if current_year in years else 0,
                key=f"reregister_year_{lookup_id}",
            )
            registration = registrations[selected_year]
            original_city = registration["City"]
            original_state = registration["State"]
            state_name = display_state(original_state)

            with st.form(f"reregister_location_{lookup_id}_{selected_year}"):
                new_city = st.text_input(
                    "Registration City", value=original_city, max_chars=50
                ).strip()
                new_state = st.selectbox(
                    "Registration State",
                    US_STATES,
                    index=US_STATES.index(state_name) if state_name in US_STATES else None,
                )
                save_location = st.form_submit_button("Save Registration Location")

            if save_location:
                if not new_city or not new_state:
                    st.error("Enter a registration city and state.")
                else:
                    try:
                        update_registration_location(
                            lookup_id,
                            selected_year,
                            new_city,
                            new_state,
                            (original_city, original_state),
                        )
                    except ValueError as error:
                        st.error(str(error))
                    except Exception:
                        st.error("Could not save the registration location. Please try again.")
                    else:
                        registration.update(City=new_city, State=normalize_state(new_state))
                        st.success(f"{selected_year} registration saved for {new_city}, {new_state}.")
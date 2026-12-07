import streamlit as st
from datetime import date
import logging
from mysql.connector import Error as MySQLError
from functions.helper_functions import US_STATE_CODES, display_state
from functions.query_functions import (
    search_tournaments,
    get_tournament_matches,
    get_tournament_standings,
    get_tournament_names,
    get_tournament_locations,
)
from functions.tournament_functions import create_tournament, get_match_types

st.title("Tournament Management")
st.write("Create and manage chess tournaments.")

search_tab, create_tab = st.tabs(["Tournament Search", "Create Tournament"])

with search_tab:
    st.header("Tournament Search")
    st.write("Search by date range, name, city, or state.")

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

    date_range = st.date_input(
        "Tournament Date Range",
        value=(),
        min_value=date(1900, 1, 1),
        max_value=date(2100, 12, 31),
        key="tournament_search_date_range",
        help="Select both dates to find tournaments active during that range.",
    )
    show_matches = st.checkbox("Display Tournament Matches")
    show_standings = st.checkbox("Display Tournament Standings")
    search_clicked = st.button("Search Tournaments", use_container_width=True)

    filters = (tournament_name, city, state, date_range)
    previous_filters = st.session_state.get("tournament_search_filters")
    if previous_filters != filters:
        st.session_state.pop("tournament_search_filters", None)
        st.session_state.pop("tournament_results", None)
        st.session_state.pop("tournament_search_error", None)

    if len(date_range) == 1:
        st.info("Select an end date to search.")
    elif search_clicked or (len(date_range) == 2 and previous_filters != filters):
        if not any(filters):
            st.warning("Please enter at least one search criterion.")
        else:
            range_start, range_end = date_range if date_range else (None, None)
            st.session_state["tournament_search_filters"] = filters
            st.session_state.pop("tournament_search_error", None)
            try:
                st.session_state["tournament_results"] = search_tournaments(
                    tournament_name=tournament_name,
                    city=city,
                    state=state,
                    range_start=range_start,
                    range_end=range_end,
                )
            except Exception as error:
                st.session_state.pop("tournament_results", None)
                st.session_state["tournament_search_error"] = f"Database error: {error}"

    tournament_results = st.session_state.get("tournament_results")
    search_error = st.session_state.get("tournament_search_error")
    if search_error:
        st.error(search_error)
    elif tournament_results == []:
        st.warning("No matching tournaments found.")

    if tournament_results:
        st.subheader("Matching Tournaments")

        if len(tournament_results) > 1:
            selected_tournament_id = st.selectbox(
                "Select Tournament",
                options=[t["TournamentID"] for t in tournament_results],
                format_func=lambda tid: next(
                    f'{t["TournamentName"]} - {t["StartDate"]} - '
                    f'{t["City"]}, {display_state(t["State"])}'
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
            st.write(f'**Location:** {tournament["City"]}, {display_state(tournament["State"])}')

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
                f'{display_state(tournament["StateRestriction"]) or "None"}'
            )

        st.divider()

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

with create_tab:
    st.header("Create a New Tournament")
    st.write("Enter the tournament information below.")

    tournament_name = st.text_input("Tournament Name", max_chars=50)

    col1, col2 = st.columns(2)

    with col1:
        start_date = st.date_input(
            "Start Date",
            value=date.today()
        )
        city = st.text_input("City", max_chars=50)

    with col2:
        end_date = st.date_input(
            "End Date",
            value=date.today()
        )
        state = st.selectbox("State", list(US_STATE_CODES), index=None)

    st.divider()

    st.subheader("Match Type")

    try:
        match_types = {row["MatchTypeID"]: row["TypeName"] for row in get_match_types()}
    except Exception:
        match_types = {}
        st.error("Could not load match types from the database.")
    else:
        if not match_types:
            st.warning("Add a match type to the database before creating a tournament.")

    match_type_id = st.selectbox(
        "Select Match Type",
        list(match_types),
        format_func=lambda match_type_id: match_types[match_type_id],
        disabled=not match_types,
    )
    rated = st.checkbox("Rated Tournament")

    st.divider()

    st.subheader("Player Restrictions")

    restrict_age = st.checkbox("Restrict by Age")

    min_age = None
    max_age = None

    if restrict_age:
        age_option = st.selectbox(
            "Age Restriction",
            ["Minimum Age", "Maximum Age", "Age Range"]
        )

        if age_option in ["Minimum Age", "Age Range"]:
            min_age = st.number_input(
                "Minimum Age",
                min_value=1,
                max_value=120,
                value=18
            )

        if age_option in ["Maximum Age", "Age Range"]:
            max_age = st.number_input(
                "Maximum Age",
                min_value=1,
                max_value=120,
                value=30
            )

    st.divider()

    restrict_gender = st.checkbox("Restrict by Gender")

    gender = None

    if restrict_gender:
        gender = st.selectbox(
            "Allowed Gender",
            ["Male", "Female"]
        )

    st.divider()

    restrict_state = st.checkbox("Restrict by Registration State")

    registration_state = None

    if restrict_state:
        registration_state = st.selectbox(
            "Allowed Registration State",
            list(US_STATE_CODES)
        )

    st.divider()

    submitted = st.button(
        "Create Tournament",
        use_container_width=True,
        disabled=not match_types,
    )

    if submitted:

        if not tournament_name.strip():
            st.error("Please enter a tournament name.")

        elif end_date < start_date:
            st.error("End date cannot be before start date.")

        elif not city.strip() or not state:
            st.error("Please enter the tournament location.")

        elif match_type_id is None:
            st.error("Please select a match type.")

        elif (
            restrict_age
            and min_age is not None
            and max_age is not None
            and max_age < min_age
        ):
            st.error("Maximum age cannot be lower than minimum age.")

        else:
            try:
                create_tournament(
                    tournament_name=tournament_name,
                    start_date=start_date,
                    end_date=end_date,
                    city=city,
                    state=state,
                    match_type_id=match_type_id,
                    min_age=min_age,
                    max_age=max_age,
                    gender={"Male": "M", "Female": "F"}.get(gender),
                    rated=rated,
                    registration_state=registration_state,
                )
            except ValueError as error:
                st.error(str(error))
            except MySQLError as error:
                st.error(f"Could not save the tournament. MySQL error {error.errno}: {error.msg}")
            except Exception:
                logging.getLogger(__name__).exception("Tournament creation failed")
                st.error("Could not save the tournament. Check the Streamlit terminal for details.")
            else:
                st.success("Tournament created successfully.")
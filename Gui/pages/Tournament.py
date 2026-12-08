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
from functions.tournament_functions import (
    assign_tournament_director,
    create_match_type,
    create_tournament,
    get_match_types,
    get_chief_director_options,
    get_tournament_directors,
    get_tournaments,
    parse_tournament_age,
)

st.title("Tournament Management")
st.write("Create and manage chess tournaments.")

search_tab, create_tab, directors_tab, match_types_tab = st.tabs(
    ["Tournament Search", "Create Tournament", "Assign Directors", "Match Types"]
)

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
        help="Select both dates to find tournaments active during that range.",
    )
    show_matches = st.checkbox("Display Tournament Matches")
    show_standings = st.checkbox("Display Tournament Standings")
    tournament_details = st.container()
    search_clicked = st.button("Search Tournaments", width="stretch")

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
        with tournament_details:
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

                try:
                    directors = get_tournament_directors(selected_tournament_id)
                except Exception:
                    logging.getLogger(__name__).exception("Could not load tournament directors")
                    st.error("Could not load tournament directors.")
                else:
                    chief_director = next(
                        (row["Director"] for row in directors if row["Role"] == "Chief"),
                        "None",
                    )
                    assistant_directors = [
                        row["Director"] for row in directors if row["Role"] == "Assistant"
                    ][:3]
                    st.write(f"**Chief Director:** {chief_director}")
                    st.write(f"**Assistant Director(s):** {', '.join(assistant_directors) or 'None'}")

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
                        width="stretch",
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
                        width="stretch",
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

    st.subheader("Chief Director")

    try:
        director_options = get_chief_director_options()
    except MySQLError:
        logging.getLogger(__name__).exception("Could not load chief director options")
        director_options = {}
        st.error("Could not load players for Chief Director.")
    else:
        if not director_options:
            st.info("Register a player before creating a tournament.")

    chief_director_id = st.selectbox(
        "Select Chief Director",
        options=list(director_options),
        index=None,
        format_func=director_options.__getitem__,
        placeholder="Search by player name or ID",
        disabled=not director_options,
    )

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

    min_age_text = None
    max_age_text = None

    if restrict_age:
        age_option = st.selectbox(
            "Age Restriction",
            ["Minimum Age", "Maximum Age", "Age Range"]
        )

        if age_option in ["Minimum Age", "Age Range"]:
            min_age_text = st.text_input("Minimum Age", value="18")

        if age_option in ["Maximum Age", "Age Range"]:
            max_age_text = st.text_input("Maximum Age", value="30")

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
        width="stretch",
        disabled=not match_types or not director_options,
    )

    if submitted:

        if not tournament_name.strip():
            st.error("Please enter a tournament name.")

        elif end_date < start_date:
            st.error("End date cannot be before start date.")

        elif not city.strip() or not state:
            st.error("Please enter the tournament location.")

        elif chief_director_id is None:
            st.error("Please select a Chief Director.")

        elif match_type_id is None:
            st.error("Please select a match type.")

        else:
            try:
                min_age = parse_tournament_age(min_age_text, "Minimum Age")
                max_age = parse_tournament_age(max_age_text, "Maximum Age")
                create_tournament(
                    tournament_name=tournament_name,
                    start_date=start_date,
                    end_date=end_date,
                    city=city,
                    state=state,
                    match_type_id=match_type_id,
                    chief_director_id=chief_director_id,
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

with directors_tab:
    st.header("Assign Tournament Directors")

    try:
        director_tournaments = {
            row["TournamentID"]: row for row in get_tournaments()
        }
    except Exception:
        logging.getLogger(__name__).exception("Could not load tournaments for director assignment")
        st.error("Could not load tournaments.")
        director_tournaments = {}
    else:
        if not director_tournaments:
            st.info("Create a tournament before assigning directors.")

    if director_tournaments:
        director_tournament_id = st.selectbox(
            "Tournament",
            list(director_tournaments),
            index=None,
            format_func=lambda tid: (
                f'{director_tournaments[tid]["TournamentName"]} '
                f'(Start Date: {director_tournaments[tid]["StartDate"]})'
            ),
        )

        if director_tournament_id is not None:
            with st.form(f"assign_director_{director_tournament_id}"):
                director_player_id = st.text_input("Director Player ID", max_chars=8)
                director_role = st.selectbox("Director Role", ("Chief", "Assistant"))
                assign_clicked = st.form_submit_button("Assign Director", width="stretch")

            if assign_clicked:
                try:
                    assign_tournament_director(
                        director_tournament_id, director_player_id, director_role.lower()
                    )
                except ValueError as error:
                    st.error(str(error))
                except Exception:
                    logging.getLogger(__name__).exception("Could not assign tournament director")
                    st.error("Could not assign the director. Check the Streamlit terminal.")
                else:
                    st.success(f"{director_role} director assigned.")

            st.subheader("Current Directors")
            try:
                directors = get_tournament_directors(director_tournament_id)
            except Exception:
                logging.getLogger(__name__).exception("Could not load tournament directors")
                st.error("Could not load the current directors.")
            else:
                if directors:
                    st.dataframe(directors, width="stretch", hide_index=True)
                else:
                    st.info("No directors have been assigned to this tournament.")

with match_types_tab:
    st.header("Match Types")

    try:
        current_match_types = get_match_types()
    except Exception:
        logging.getLogger(__name__).exception("Could not load match types")
        st.error("Could not load the current match types.")
    else:
        if current_match_types:
            st.dataframe(
                [{"Match Type": row["TypeName"]} for row in current_match_types],
                width="stretch",
                hide_index=True,
            )
        else:
            st.info("No match types are set up yet.")

    if confirmation := st.session_state.pop("match_type_created", None):
        st.success(confirmation)

    with st.form("create_match_type_form"):
        type_name = st.text_input("New Match Type Name", max_chars=100)
        submitted_type = st.form_submit_button("Create Match Type", width="stretch")

    if submitted_type:
        try:
            player_count = create_match_type(type_name)
        except ValueError as error:
            st.error(str(error))
        except Exception:
            logging.getLogger(__name__).exception("Could not create match type")
            st.error("Could not create the match type. Check the Streamlit terminal.")
        else:
            st.session_state["match_type_created"] = (
                f"{type_name.strip()} created. Starting ratings added for {player_count} players."
            )
            st.rerun()
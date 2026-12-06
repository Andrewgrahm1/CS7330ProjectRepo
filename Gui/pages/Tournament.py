import streamlit as st
from datetime import date

st.title("Tournament Management")
st.write("Create and manage chess tournaments.")

create_tab, view_tab = st.tabs([
    "Create Tournament",
    "View Tournaments"
])

with create_tab:

    st.header("Create a New Tournament")
    st.write("Enter the tournament information below.")

    tournament_name = st.text_input("Tournament Name")

    col1, col2 = st.columns(2)

    with col1:
        start_date = st.date_input(
            "Start Date",
            value=date.today()
        )
        city = st.text_input("City")

    with col2:
        end_date = st.date_input(
            "End Date",
            value=date.today()
        )
        state = st.text_input("State")

    st.divider()

    st.subheader("Match Types")

    match_types = st.multiselect(
        "Select Match Types",
        ["Blitz", "Rapid", "Classical"],
        help="Select the match types offered by this tournament."
    )

    st.divider()

    st.subheader("Player Restrictions")

    # AGE RESTRICTION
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
                min_value=0,
                max_value=120,
                value=18
            )

        if age_option in ["Maximum Age", "Age Range"]:
            max_age = st.number_input(
                "Maximum Age",
                min_value=0,
                max_value=120,
                value=30
            )

    st.divider()

    # GENDER RESTRICTION
    restrict_gender = st.checkbox("Restrict by Gender")

    gender = None

    if restrict_gender:
        gender = st.selectbox(
            "Allowed Gender",
            ["Male", "Female"]
        )

    st.divider()

    # STATE RESTRICTION
    restrict_state = st.checkbox("Restrict by Registration State")

    registration_state = None

    if restrict_state:
        registration_state = st.selectbox(
            "Allowed Registration State",
            [
                "Alabama", "Alaska", "Arizona", "Arkansas",
                "California", "Colorado", "Connecticut", "Delaware",
                "Florida", "Georgia", "Hawaii", "Idaho",
                "Illinois", "Indiana", "Iowa", "Kansas",
                "Kentucky", "Louisiana", "Maine", "Maryland",
                "Massachusetts", "Michigan", "Minnesota", "Mississippi",
                "Missouri", "Montana", "Nebraska", "Nevada",
                "New Hampshire", "New Jersey", "New Mexico", "New York",
                "North Carolina", "North Dakota", "Ohio", "Oklahoma",
                "Oregon", "Pennsylvania", "Rhode Island", "South Carolina",
                "South Dakota", "Tennessee", "Texas", "Utah",
                "Vermont", "Virginia", "Washington", "West Virginia",
                "Wisconsin", "Wyoming"
            ]
        )

    st.divider()

    # SUBMIT TOURNAMENT
    submitted = st.button(
        "Create Tournament",
        use_container_width=True
    )

    if submitted:

        if not tournament_name:
            st.error("Please enter a tournament name.")

        elif end_date < start_date:
            st.error("End date cannot be before start date.")

        elif not city or not state:
            st.error("Please enter the tournament location.")

        elif not match_types:
            st.error("Please select at least one match type.")

        elif (
            restrict_age
            and min_age is not None
            and max_age is not None
            and max_age < min_age
        ):
            st.error("Maximum age cannot be lower than minimum age.")

        else:
            st.success("Tournament information is ready to be submitted.")
            st.info("Database functionality will be connected later.")

# View Tournament

    with view_tab:

        st.header("Existing Tournaments")

        search_name = st.text_input(
            "Tournament Name",
            placeholder="Enter tournament name"
        )

        if st.button("Search Tournaments"):

            if not search_name:
                st.warning("Please enter a tournament name.")

            else:
                st.info("Tournament search will be connected to the database later.")

        st.divider()

        st.subheader("Tournament Results")

        st.write("Tournament search results will appear here.")
        
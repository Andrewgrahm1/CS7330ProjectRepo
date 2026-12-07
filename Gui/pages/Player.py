import streamlit as st
from datetime import date
#Update to reflect player registeration function name
from functions.player_functions import (
    register_player,
    register_existing_player,
    get_player
)

st.title("Player Management")
st.write("Register new players and manage player registration information.")

new_player_tab, registration_tab = st.tabs([
    "Register New Player",
    "Previous Regestration"
])

with new_player_tab:

    st.header("Register a New Player")
    st.write("Enter player's personal information below.")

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
            last_name = st.text_input("Last Name")

            birthdate = st.date_input(
                "Date of Birth",
                value=date(2000, 1, 1),
                min_value=date(1900, 1, 1),
                max_value=date.today()
            )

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
            state = st.selectbox("State",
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
            ])

        submitted = st.form_submit_button(
            "Register Player",
            use_container_width=True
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
        "who was already registered in a previous year."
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
            state = st.selectbox("Registration State",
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

        submitted = st.form_submit_button(
            "Add Previous Registration",
            use_container_width=True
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
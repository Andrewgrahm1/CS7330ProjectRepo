US_STATE_CODES = {
    "Alabama": "AL",
    "Alaska": "AK",
    "Arizona": "AZ",
    "Arkansas": "AR",
    "California": "CA",
    "Colorado": "CO",
    "Connecticut": "CT",
    "Delaware": "DE",
    "Florida": "FL",
    "Georgia": "GA",
    "Hawaii": "HI",
    "Idaho": "ID",
    "Illinois": "IL",
    "Indiana": "IN",
    "Iowa": "IA",
    "Kansas": "KS",
    "Kentucky": "KY",
    "Louisiana": "LA",
    "Maine": "ME",
    "Maryland": "MD",
    "Massachusetts": "MA",
    "Michigan": "MI",
    "Minnesota": "MN",
    "Mississippi": "MS",
    "Missouri": "MO",
    "Montana": "MT",
    "Nebraska": "NE",
    "Nevada": "NV",
    "New Hampshire": "NH",
    "New Jersey": "NJ",
    "New Mexico": "NM",
    "New York": "NY",
    "North Carolina": "NC",
    "North Dakota": "ND",
    "Ohio": "OH",
    "Oklahoma": "OK",
    "Oregon": "OR",
    "Pennsylvania": "PA",
    "Rhode Island": "RI",
    "South Carolina": "SC",
    "South Dakota": "SD",
    "Tennessee": "TN",
    "Texas": "TX",
    "Utah": "UT",
    "Vermont": "VT",
    "Virginia": "VA",
    "Washington": "WA",
    "West Virginia": "WV",
    "Wisconsin": "WI",
    "Wyoming": "WY",
}

_STATE_CODE_BY_INPUT = {
    label.casefold(): code
    for name, code in US_STATE_CODES.items()
    for label in (name, code)
}

def normalize_state(state: str | None) -> str | None:
    """Return the two-letter code for a U.S. state, or preserve None."""
    if state is None:
        return None

    normalized = " ".join(state.split()).casefold()
    try:
        return _STATE_CODE_BY_INPUT[normalized]
    except KeyError:
        raise ValueError(f"Invalid U.S. state: {state!r}") from None

_STATE_NAME_BY_CODE = {code: name for name, code in US_STATE_CODES.items()}

def display_state(state: str | None) -> str | None:
    try:
        return _STATE_NAME_BY_CODE.get(normalize_state(state), state)
    except ValueError:
        return state

import pandas as pd
import streamlit as st
import ratings
from database import connect_db

st.title("Update Player Ratings")
st.write("Choose a tournament and update the players' ratings based on its matches.")
st.divider()

def score_text(x):
    return f"{x:g}"

def tournament_label(t):
    dates = str(t["StartDate"])
    if t["EndDate"] != t["StartDate"]:
        dates += f" to {t['EndDate']}"
    return f"{t['TournamentName']}  ({dates})  ·  {t['TypeName'] or 'no match type'}"

def matches_table(matches):
    return pd.DataFrame([{
        "Match": i + 1,
        "Date": str(m["date"]),
        "Home player": m["home_name"],
        "Result": f"{score_text(m['home_score'])} - {score_text(m['road_score'])}",
        "Road player": m["road_name"],
        "Home rating": f"{m['home_before']} → {m['home_after']}",
        "Road rating": f"{m['road_before']} → {m['road_after']}",
    } for i, m in enumerate(matches)])

def ratings_after_each_match(matches):
    current = {}
    for m in matches:
        current.setdefault(m["home_name"], m["home_before"])
        current.setdefault(m["road_name"], m["road_before"])
    start = {"After match": "Start"}
    start.update(current)
    rows = [start]
    for i, m in enumerate(matches):
        current[m["home_name"]] = m["home_after"]
        current[m["road_name"]] = m["road_after"]
        row = {"After match": str(i + 1)}
        row.update(current)
        rows.append(row)
    return pd.DataFrame(rows).set_index("After match")

def show_tournament_result(t):
    if not t["matches"]:
        st.write("No matches with a result in this tournament.")
        return
    st.markdown("**Matches rated, in order of input**")
    st.dataframe(matches_table(t["matches"]), hide_index=True, width="stretch")
    st.markdown("**Every player's rating after each match**")
    st.dataframe(ratings_after_each_match(t["matches"]), width="stretch")

try:
    conn = connect_db()
except Exception as e:
    st.error(f"Could not connect to the database: {e}")
    st.stop()

history_tab, update_tab = st.tabs(["View Ratings", "Update Ratings"])

try:
    with history_tab:
        st.header("Historical Player Ratings")
        try:
            history = ratings.get_all_rating_history(conn)
        except Exception as error:
            st.error(f"Could not load rating history: {error}")
        else:
            if history:
                st.dataframe(history, hide_index=True, width="stretch")
            else:
                st.info("No player rating history has been recorded yet.")

    with update_tab:
        st.header("1. Choose a tournament")
        tournaments = ratings.list_tournaments(conn)
        if not tournaments:
            st.info("There are no tournaments in the database yet.")
            st.stop()

        by_id = {t["TournamentID"]: t for t in tournaments}
        tid = st.selectbox("Tournament", list(by_id),
                           format_func=lambda i: tournament_label(by_id[i]),
                           key="tournament_pick")
        chosen = by_id[tid]

        st.header("2. Matches without a result")
        unfinished = ratings.get_unfinished_matches(conn, tid)

        if not unfinished:
            st.success("Every match in this tournament has a result.")
        else:
            st.warning(f"{len(unfinished)} match(es) have no result. For each one, either "
                       "enter the result or remove the match from the tournament.")
            for m in unfinished:
                with st.container(border=True):
                    st.markdown(f"**Match {m['MatchOrder']}** · "
                                f"**{m['HomeName']}** (home) vs **{m['RoadName']}** (road), "
                                f"{m['MatchDate']}")
                    home_score = st.number_input(
                        f"{m['HomeName']}'s score (the road player gets 1 minus this)",
                        min_value=0.0, max_value=1.0, value=0.5, step=0.5,
                        key=f"score_{m['MatchID']}")
                    st.caption(f"{m['RoadName']} will get {score_text(1 - home_score)}")
                    save_col, remove_col = st.columns(2)
                    if save_col.button(
                        "Save Result",
                        key=f"save_{m['MatchID']}",
                        type="primary",
                        width="stretch",
                    ):
                        try:
                            ratings.set_match_result(conn, m["MatchID"], home_score, 1 - home_score)
                            st.rerun()
                        except ValueError as e:
                            st.error(str(e))
                    if remove_col.button(
                        "Remove Match",
                        key=f"remove_{m['MatchID']}",
                        width="stretch",
                    ):
                        ratings.remove_match(conn, m["MatchID"])
                        st.rerun()

        st.header("3. Update ratings")
        if chosen["Rated"]:
            st.info("This tournament has been rated before. Rating it again recalculates "
                    "everything for this match type.")

        if st.button("Update ratings for this tournament", type="primary",
                     disabled=bool(unfinished)):
            try:
                result = ratings.rate_tournament(conn, tid)
                st.session_state["rating_result"] = (tid, result)
                st.rerun()
            except ValueError as e:
                st.error(str(e))
            except Exception as e:
                st.error(f"Rating failed, nothing was saved: {e}")
        if unfinished:
            st.caption("Deal with the matches without a result first.")

        saved = st.session_state.get("rating_result")
        if saved and saved[0] == tid:
            result = saved[1]
            st.divider()
            st.header("Results")
            st.write(f"Match type: **{result['type_name']}**. All rated {result['type_name']} "
                     "tournaments were replayed in date order, starting everyone at 100.")

            this_t = [t for t in result["tournaments"] if t["position"] == "this"]
            later = [t for t in result["tournaments"] if t["position"] == "later"]
            earlier = [t for t in result["tournaments"] if t["position"] == "earlier"]

            for t in this_t:
                st.subheader(f"{t['name']} ({t['start']})")
                show_tournament_result(t)

            if later:
                st.warning(f"{len(later)} later tournament(s) of this type had already been rated, "
                           "so they were re-rated using the new ratings:")
                for t in later:
                    st.subheader(f"Re-rated: {t['name']} ({t['start']})")
                    show_tournament_result(t)

            if earlier:
                with st.expander(f"Earlier tournaments replayed ({len(earlier)}), results unchanged"):
                    for t in earlier:
                        st.subheader(f"{t['name']} ({t['start']})")
                        show_tournament_result(t)
finally:
    conn.close()
# ----------------------------------------------------------------------------------
## IMPORTS
# ----------------------------------------------------------------------------------

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import asyncio

from src.main import (
    get_chess_dataframes,
    run_chess_analysis,
)

from src.download_save_load import (
    download_chess_games,
)

from src.statistics import *
from src.puzzles import generate_chess_puzzles, run_puzzle_viewer_streamlit

asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

# ----------------------------------------------------------------------------------
## SETUP
# ----------------------------------------------------------------------------------

st.set_page_config(page_title="Chess Analytics", layout="wide")
st.title("♟️ Chess Analytics Project")

# ----------------------------------------------------------------------------------
## SESSION STATE
# ----------------------------------------------------------------------------------

defaults = {
    "username": "",
    "games_df": None,
    "moves_df": None,
    "engine_result_df": None,
    "analysis_time_control": "rapid",
    "analysis_n_games": 100,
    "analysis_depth": 10,
    "load_clicked": False,
}

for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ----------------------------------------------------------------------------------
## LOAD DATA
# ----------------------------------------------------------------------------------

def load_data(username: str):
    download_chess_games(username)
    return get_chess_dataframes(username)


# ----------------------------------------------------------------------------------
## ENGINE ANALYSIS
# ----------------------------------------------------------------------------------

@st.cache_data
def analyze_games(games_df, moves_df, tc, n_games, depth):
    return run_chess_analysis(games_df, moves_df, tc, n_games, depth)

# ----------------------------------------------------------------------------------
## USER INPUT
# ----------------------------------------------------------------------------------

st.session_state.username = st.text_input(
    "Chess.com username",
    value=st.session_state.username
)

# ----------------------------------------------------------------------------------
## LOAD BUTTON
# ----------------------------------------------------------------------------------

if st.button("Load games"):
    if not st.session_state.username:
        st.warning("Enter username")
        st.stop()

    st.session_state.load_clicked = True

if st.session_state.load_clicked:
    with st.spinner("Loading games..."):
        games_df, moves_df = load_data(st.session_state.username)

    st.session_state.games_df = games_df
    st.session_state.moves_df = moves_df

    st.session_state.load_clicked = False

# STOP IF NOT LOADED
if st.session_state.games_df is None or st.session_state.moves_df is None:
    st.info("Please load games first.")
    st.stop()

games_df = st.session_state.games_df
moves_df = st.session_state.moves_df

st.success(f"User: {st.session_state.username}")

# ----------------------------------------------------------------------------------
## SIDEBAR CONTROLS
# ----------------------------------------------------------------------------------

st.sidebar.header("Engine Analysis")

tc = st.sidebar.selectbox(
    "Time control",
    ["rapid", "blitz", "bullet"]
)

# FILTER
tc_df = games_df.copy()
tc_df = tc_df[tc_df["time_class"] == tc]

max_games = max(10, len(tc_df)) if len(tc_df) > 0 else 10

n_games = st.sidebar.slider(
    "Number of games",
    10,
    max_games,
    min(100, max_games)
)

depth = st.sidebar.slider(
    "Stockfish depth",
    5,
    20,
    10
)

# ----------------------------------------------------------------------------------
## TABS / LAYOUT
# ----------------------------------------------------------------------------------

tab_dashboard, tab_engine, tab_openings, tab_blunders, tab_puzzles = st.tabs([
    "Dashboard",
    "Engine Analysis",
    "Openings",
    "Blunders",
    "Puzzles",
])

# ----------------------------
# DASHBOARD (compact overview)
# ----------------------------
with tab_dashboard:
    st.header("Dashboard — Snapshot")

    # Filters
    fc1, fc2 = st.columns(2)
    with fc1:
        time_control = st.selectbox(
            "Time control filter",
            ["All", "Rapid", "Blitz", "Bullet"]
        )
    with fc2:
        rating_filter = st.selectbox(
            "Game type",
            ["All", "Rated", "Unrated"]
        )

    df_filtered = games_df.copy()
    if time_control != "All":
        df_filtered = df_filtered[df_filtered["time_class"] == time_control.lower()]
    if rating_filter == "Rated":
        df_filtered = df_filtered[df_filtered["rated"] == True]
    elif rating_filter == "Unrated":
        df_filtered = df_filtered[df_filtered["rated"] == False]

    # Top metrics row
    total_games = len(df_filtered)
    wins = (df_filtered["result"] == "Win").sum()
    win_rate = (wins / total_games * 100) if total_games > 0 else 0

    acc_df = accuracy_table(df_filtered)
    try:
        avg_accuracy = acc_df.mean().mean()
    except Exception:
        avg_accuracy = None

    diversity, effective = opening_diversity_index(df_filtered)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Games", f"{total_games}")
    c2.metric("Win rate", f"{win_rate:.1f}%")
    c3.metric("Avg accuracy", f"{avg_accuracy:.1f}" if pd.notna(avg_accuracy) else "—")
    c4.metric("Opening diversity", f"{diversity:.2f}")

    # Compact plots row
    p1, p2, p3, p4 = st.columns(4)

    with p1:
        st.subheader("Results")
        try:
            fig_r = plot_results_dashboard(df_filtered)
            st.pyplot(fig_r)
        except Exception:
            st.info("Results chart unavailable")

    with p2:
        st.subheader("Chi-square")
        try:
            fig_c = chi_square_analysis(df_filtered)
            st.pyplot(fig_c)
        except Exception:
            st.info("Chi-square unavailable")

    with p3:
        st.subheader("By Hour")
        try:
            fig_h = daytime(df_filtered)
            st.pyplot(fig_h)
        except Exception:
            st.info("Hour chart unavailable")

    with p4:
        st.subheader("Blunder Severity")
        if st.session_state.engine_result_df is not None:
            try:
                fig_b = plot_blunder_severity(st.session_state.engine_result_df)
                st.pyplot(fig_b)
            except Exception:
                st.info("Blunder severity unavailable")
        else:
            st.info("Run engine analysis to populate blunder charts")

    # Small tables / lists
    t1, t2 = st.columns(2)
    with t1:
        st.subheader("Top Openings")
        try:
            openings(df_filtered)
            st.pyplot(plt.gcf())
        except Exception:
            st.info("Openings unavailable")

    with t2:
        st.subheader("Time Period Winrates")
        try:
            tp = time_period_analysis(df_filtered)["winrate"]
            st.dataframe(tp.set_index("time_period"))
        except Exception:
            st.info("Time period data unavailable")

# ----------------------------
# ENGINE ANALYSIS (larger charts)
# ----------------------------
with tab_engine:
    st.header("Engine Analysis")

    st.markdown("Run Stockfish analysis and explore blunder details and conversion stats.")

    run_btn = st.button("Run engine analysis now")
    if run_btn:
        with st.spinner("Running engine analysis..."):
            res_df, mv_df = analyze_games(games_df, moves_df, tc, n_games, depth)
        st.session_state.engine_result_df = res_df
        st.success("Engine analysis complete")

    if st.session_state.engine_result_df is None:
        st.info("Run engine analysis to view engine-driven charts and tables.")
    else:
        st.subheader("Blunder Summary")
        stats = blunder_summary(st.session_state.engine_result_df)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total blunders", stats["total"])
        c2.metric("White", stats["white"])
        c3.metric("Black", stats["black"])
        c4.metric("Games w/ blunder", stats["games_with_blunder"])

        st.subheader("Conversion Collapse")
        conv_thresh = st.slider("Winning threshold (cp)", 300, 1000, 300, step=50)
        cf = conversion_collapse(st.session_state.engine_result_df, conv_thresh)
        cc1, cc2, cc3 = st.columns(3)
        cc1.metric("Winning games", cf["winning_games"])
        cc2.metric("Collapsed games", cf["collapse_games"])
        cc3.metric("Collapse rate", f"{cf['collapse_rate']:.1f}%")

        st.subheader("Evaluation timeline — select a game")
        try:
            uuids = st.session_state.engine_result_df["link_id"].unique().tolist()
            sel = st.selectbox("Game", uuids)
            st.pyplot(plot_game(st.session_state.engine_result_df, sel))
        except Exception:
            st.info("Game plot unavailable")

# ----------------------------
# OPENINGS
# ----------------------------
with tab_openings:
    st.header("Openings")
    st.markdown("Analyze your openings and diversity")
    try:
        diversity, effective = opening_diversity_index(df_filtered)
        st.metric("Opening diversity", f"{diversity:.2f}")
        st.metric("Effective repertoire", f"{effective}")
        openings(df_filtered)
        st.pyplot(plt.gcf())
    except Exception as e:
        st.info(f"Openings unavailable: {e}")

# ----------------------------
# BLUNDERS
# ----------------------------
with tab_blunders:
    st.header("Blunders")
    if st.session_state.engine_result_df is None:
        st.info("Run engine analysis to see blunder analytics")
    else:
        st.subheader("Where and when")
        st.pyplot(plot_blunder_location(st.session_state.engine_result_df))
        st.pyplot(plot_blunders_by_move_phase(st.session_state.engine_result_df))

        st.subheader("By thinking time / clock")
        bt = blunders_by_thinking_time(st.session_state.engine_result_df)
        bc = blunders_by_clock_before(st.session_state.engine_result_df)
        st.dataframe(bt)
        st.dataframe(bc)

# ----------------------------
# PUZZLES
# ----------------------------
with tab_puzzles:
    st.header("Puzzles")
    if st.session_state.engine_result_df is None:
        st.info("Run engine analysis to generate puzzles")
    else:
        puzzles_df = generate_chess_puzzles(st.session_state.engine_result_df)
        run_puzzle_viewer_streamlit(puzzles_df)

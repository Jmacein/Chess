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
    download_chess_games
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
### (if inputs are changed, it analyzes all games again. maybe we can change it ?)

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

run = st.sidebar.button("🚀 Run analysis")

# ----------------------------------------------------------------------------------
## RUN ENGINE SIDEBAR
# ----------------------------------------------------------------------------------
if run:
    st.session_state.analysis_time_control = tc
    st.session_state.analysis_n_games = n_games
    st.session_state.analysis_depth = depth

    with st.spinner("Running engine analysis..."):
        result_df, moves_df = analyze_games(
            games_df,
            moves_df,
            tc,
            n_games,
            depth
        )

    st.session_state.engine_result_df = result_df
    st.success("Analysis complete")

# ----------------------------------------------------------------------------------
## TABS
# ----------------------------------------------------------------------------------
tab1, tab2 = st.tabs(["Overview", "Puzzles"])

# =====================================
# OVERVIEW (NO ENGINE REQUIRED)
# =====================================

with tab1:

    st.header("Performance Overview")

    # -------------------------
    # FILTERS
    # -------------------------

    col1, col2 = st.columns(2)

    with col1:
        time_control = st.selectbox(
            "Time control filter",
            ["All", "Rapid", "Blitz", "Bullet"]
        )

    with col2:
        rating_filter = st.selectbox(
            "Game type",
            ["All", "Rated", "Unrated"]
        )

    df_filtered = games_df.copy()

    if time_control != "All":
        df_filtered = df_filtered[
            df_filtered["time_class"] == time_control.lower()
        ]

    if rating_filter == "Rated":
        df_filtered = df_filtered[df_filtered["rated"] == True]

    elif rating_filter == "Unrated":
        df_filtered = df_filtered[df_filtered["rated"] == False]

    # ----------------------------------------------------------------------------------
    # STATS
    # ----------------------------------------------------------------------------------

    try:
        # -------------------------
        ## RESULTS OVERVIEW
        # -------------------------

        fig1 = plot_results_dashboard(df_filtered)
        st.pyplot(fig1)

        # -------------------------
        ## CHI-SQUARE
        # -------------------------

        st.markdown("""
        ### 🎲 Chi-Square Residual Heatmap

        This heatmap shows which **Result-Color** combinations are unusually common or uncommon.

        🟦 **Negative values** → Less frequent than expected  
        🟥 **Positive values** → More frequent than expected  
        ⚪ **Values near 0** → Close to expected  

        🎨 **Darker colors indicate more unusual deviations from expectation.**
        """)

        fig2 = chi_square_analysis(df_filtered)
        st.pyplot(fig2)

        # -------------------------
        ## ACCURACY
        # -------------------------

        st.markdown("### 📊 Accuracy")
        acc_df = accuracy_table(games_df)

        col1, col2, col3 = st.columns(3)

        def safe(v):
            return f"{v:.1f}" if pd.notna(v) else "—"

        with col1:
            st.metric("White Win", safe(acc_df.loc["Win", "White"]))
            st.metric("White Draw", safe(acc_df.loc["Draw", "White"]))
            st.metric("White Loss", safe(acc_df.loc["Loss", "White"]))

        with col2:
            st.metric("Black Win", safe(acc_df.loc["Win", "Black"]))
            st.metric("Black Draw", safe(acc_df.loc["Draw", "Black"]))
            st.metric("Black Loss", safe(acc_df.loc["Loss", "Black"]))

        # -------------------------
        ## TIME OF DAY
        # -------------------------

        st.markdown("### 🕒 Time of Day")

        result = time_period_analysis(games_df)

        winrate = result["winrate"].sort_values("win_rate", ascending=False)

        cols = st.columns(len(winrate))
        for col, (_, row) in zip(cols, winrate.iterrows()):
            with col:
                st.metric(
                    row["time_period"],
                    f"{row['win_rate']:.1f}%",
                    f"{int(row['games'])} games"
                )

    # -------------------------
    ## STATS ERROR
    # -------------------------

    except Exception as e:
        st.warning(f"Stats error: {e}")

    # ----------------------------------------------------------------------------------
    ## BLUNDERS STATS (ENGINE DEPENDENT)
    # ----------------------------------------------------------------------------------

    st.markdown("### 🧨 Blunders")

    st.caption(
        f"{tc} | {n_games} games | depth {depth}"
    )
    
    # -------------------------
    ## BLUNDER SUMMARY
    # -------------------------

    if st.session_state.engine_result_df is None:
        st.info("Run engine analysis to see blunders")
    else:
        stats = blunder_summary(st.session_state.engine_result_df)

        st.markdown(
            f"You blundered at least once in {stats['games_with_blunder']} games "
            f"out of {st.session_state.engine_result_df['link_id'].nunique()} games."
        )

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total", stats["total"])
        c2.metric("White", stats["white"])
        c3.metric("Black", stats["black"])
        c4.metric("Blunders / game", round(stats["total"] / st.session_state.engine_result_df["link_id"].nunique(), 2))

        st.pyplot(plot_blunder_severity(st.session_state.engine_result_df))
    
    # -------------------------
    ## BLUNDERS LOCATION
    # -------------------------

    st.markdown("## 🧠 Where Your Blunders Occur")

    if st.session_state.engine_result_df is None:
        st.info("Run engine analysis first.")
    else:

        counts = blunder_location(st.session_state.engine_result_df)

        st.markdown("### 📊 Distribution")

        cols = st.columns(len(counts))

        for col, label, value in zip(cols, counts.index, counts.values):
            col.metric(label, int(value))

        st.markdown("### 📈 Visualization")

        st.pyplot(plot_blunder_location(st.session_state.engine_result_df))

    # -------------------------
    ## BLUNDERS BY MOVE
    # -------------------------

    st.markdown("## ♟️ Blunders by Game Phase")

    if st.session_state.engine_result_df is None:
        st.info("Run engine analysis first.")
    else:

        counts = blunders_by_move_phase(st.session_state.engine_result_df)

        st.markdown("### 📊 Distribution")

        cols = st.columns(len(counts))

        for col, label, value in zip(cols, counts.index, counts.values):
            col.metric(label, int(value))

        st.markdown("### 📈 Visualization")

        st.pyplot(plot_blunders_by_move_phase(st.session_state.engine_result_df))

    # -------------------------
    ## GAME CONVERSION STATS
    # -------------------------

    st.markdown("## 🏁 Conversion Collapse")

    if st.session_state.engine_result_df is None:
        st.info("Run engine analysis first.")
    else:

        conversion_threshold = st.slider(
            "Winning threshold (centipawn advantage)",
            min_value=300,
            max_value=1000,
            value=300,
            step=50
        )

        cf = conversion_collapse(st.session_state.engine_result_df, conversion_threshold)

        col1, col2, col3 = st.columns(3)

        col1.metric("Winning games", cf["winning_games"])
        col2.metric("Collapsed games", cf["collapse_games"])
        col3.metric("Rate (%)", f"{cf['collapse_rate']:.1f}%")

        st.markdown("### 📂 Games where you lost after " f"{conversion_threshold}" " advantage")

        if cf["collapse_uuids"]:
            st.write(cf["collapse_uuids"])
        else:
            st.info("No collapse games found 🎉")

# ----------------------------------------------------------------------------------
## PUZZLES
# ----------------------------------------------------------------------------------

with tab2:

    st.header("Puzzles")

    if st.session_state.engine_result_df is None:
        st.info("Run engine analysis to generate puzzles")
    else:
        puzzles_df = generate_chess_puzzles(st.session_state.engine_result_df)
        run_puzzle_viewer_streamlit(puzzles_df)
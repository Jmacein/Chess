# ----------------------------------------------------------------------------------
## IMPORTS & CONFIGURATION
# ----------------------------------------------------------------------------------

import json
import chess.engine
import sys
from pathlib import Path
import pandas as pd
from IPython.display import clear_output

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import *
from src.functions import evaluate, is_blunder, classify_move

# ----------------------------------------------------------------------------------
## HELPER FUNCTIONS
# ----------------------------------------------------------------------------------

def save_cache(cache):
    """Save evaluations cache to JSON file."""
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2)


def load_evaluation_cache():
    """Load cached evaluations from JSON file."""
    if CACHE_FILE.exists():
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                cache = json.load(f)
            print(f"📦 Loaded {len(cache)} cached evaluations")
            return cache
        except:
            print("⚠️ Error opening cache file")
            return {}
    else:
        print("📦 No cache found, starting fresh")
        return {}


def get_cache_key(game_id, move_no, turn):
    """Create unique key for each evaluation."""
    return f"{game_id}{move_no}{turn}"


def analyze_n_games(
    games_df: pd.DataFrame,
    moves_df: pd.DataFrame,
    time_control: str = None,
    n_games: int = 50,
    depth: int = 10,
):
    """
    Analyze chess games and cache evaluations with FEN positions.

    For each move in the selected games, computes and caches:
        - Engine evaluation at >= the specified depth
        - FEN of the board position
        - Evaluation at the current depth (overwrites if depth is larger)

    The cache structure is:
        {cache_key: {'eval': {depth: eval_value}, 'fen': fen_string}}

    If a position already exists in cache with a lower depth, it will be
    overwritten with the new deeper evaluation. If it exists with the same
    or higher depth, the cached value is kept.

    Parameters
    ----------
    games_df : pd.DataFrame
        DataFrame containing game metadata (requires 'uuid', 'time_control', 'end_time')
    moves_df : pd.DataFrame
        DataFrame containing move data (requires 'uuid', 'move_index', 'turn', 'move')
    time_control : str, default=None
        Filter by time control ("blitz", "rapid", "classical").
        If None, includes all time controls.
    n_games : int, default=50
        Number of most recent games to analyze.
        Use -1 to analyze all games from the filtered set.
    depth : int, default=10
        Stockfish analysis depth. Higher = more accurate but slower.
        If a position was already cached at depth >= current depth, it's skipped.
        If cached depth < current depth, it's recomputed and updated.

    Returns
    -------
    None
        This function doesn't return anything. Results are saved to cache file
        at DATA_PROCESSED_DIR / "evaluation_cache" / "move_evaluations.json"

    Notes
    -----
    - Cache persists between runs (saved to disk as JSON)
    - Progress is saved every 100 moves to prevent data loss
    - FEN strings allow board reconstruction without re-playing moves
    """
    # Filter games with given time_control
    if time_control is not None:
        if (
            "time_class" in games_df.columns
            and time_control in games_df["time_class"].unique()
        ):
            filtered_games = games_df[games_df["time_class"] == time_control]
        elif (
            "time_control" in games_df.columns
            and time_control in games_df["time_control"].unique()
        ):
            filtered_games = games_df[games_df["time_control"] == time_control]
        else:
            print("❌ time_control not found")
            print(
                "Available time_class values:",
                games_df["time_class"].unique() if "time_class" in games_df else "N/A",
            )
            print(
                "Available time_control values:",
                (
                    games_df["time_control"].unique()
                    if "time_control" in games_df
                    else "N/A"
                ),
            )
            return pd.DataFrame()
    else:
        filtered_games = games_df

    # take n_games
    if n_games == -1:
        selected_games = filtered_games["uuid"].drop_duplicates()
    else:
        selected_games = filtered_games["uuid"].drop_duplicates().iloc[:n_games]

    moves = moves_df[moves_df["uuid"].isin(selected_games)].copy()

    if moves.empty:
        print("⚠️ No moves found after filtering")
        return

    print(f"✅ Games selected: {len(selected_games)}")
    print(f"✅ Moves selected: {len(moves)}")

    # LOAD CACHE
    cache = load_evaluation_cache()
    cached_count = 0
    computed_count = 0

    engine = None

    # PROCESS
    rows = []

    for game_id, game_df in moves.groupby("uuid"):
        board = chess.Board()

        game_df = game_df.sort_values("move_index", ascending=True)

        # Calculate evaluations move by move
        for _, row in game_df.iterrows():
            move = None
            try:
                move = board.parse_san(row["move"])
                board.push(move)
            except:
                print(f"Error in parsing move {move} in game {game_id}")
                continue

            fen = board.fen()

            cache_key = get_cache_key(game_id, row["move_no"], row["turn"])

            if cache_key in cache:
                stored_depth = int(list(cache.get(cache_key).get("eval").keys())[0])
            else:
                cache[cache_key] = {"eval": {str(depth): None}, "fen": fen}
                stored_depth = 0
            if depth > stored_depth:
                if engine is None:
                    # Start engine only when needed
                    print(f"🚀 Starting Stockfish engine...")
                    engine = chess.engine.SimpleEngine.popen_uci(str(STOCKFISH_PATH))

                eval = evaluate(board=board, engine=engine, depth=depth)
                cache[cache_key]["eval"] = {str(depth): eval}
                computed_count += 1

            # Save cache incrementally every 100 new evaluations
            if computed_count % 100 == 0:
                save_cache(cache)
                print(
                    f"💾 Saved {len(cache)}/{len(moves)} evaluations to cache... Progress: {len(cache)*100/len(moves): .0f}%",
                    end="\r",
                )

    # Save final cache
    if computed_count > 0:
        save_cache(cache)
        print(f"💾 Saved {len(cache)} evaluations to cache {' '*30}")

    # Close engine if it was started
    if engine:
        engine.quit()
        print("🔒 Engine closed")


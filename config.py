from pathlib import Path

# ============================================================
# USER SETTINGS
# ============================================================

# Your Chess.com username
MY_CHESS_USERNAME = "Perryyy1"

# Timezone for converting timestamps
TIMEZONE = "Europe/Amsterdam"

# User-Agent for Chess.com API
USER_AGENT = "Contact me at maceinjorge@gmail.com"


# ============================================================
# PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).parent

DATA_RAW_DIR = PROJECT_ROOT / "data" / "raw"
DATA_PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

# Ensure directories exist
DATA_RAW_DIR.mkdir(parents=True, exist_ok=True)
DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# CACHE FILES
# ============================================================

CACHE_DIR = DATA_PROCESSED_DIR / "evaluation_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# Minimal cache (Option B1): stores eval_before and eval_after per move
CACHE_FILE = CACHE_DIR / f"move_evaluations_{MY_CHESS_USERNAME}.json"


# ============================================================
# STOCKFISH ENGINE PATH
# ============================================================

# Windows Stockfish executable path (raw string is okay)
STOCKFISH_PATH = r"C:\stockfish\stockfish-windows-x86-64-avx2.exe"


# ============================================================
# MOVE CLASSIFICATION THRESHOLDS
# ============================================================

BEST_LL = -10
EXCELLENT_LL = -30
GOOD_LL = -50
INACCURACY_LL = -100
MISTAKE_LL = -300

# ============================================================
# FILE NAMING
# ============================================================

# Path for downloaded raw games JSON
GAMES_JSON_PATH = DATA_RAW_DIR / f"ChessGames_{MY_CHESS_USERNAME}.json"

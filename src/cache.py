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




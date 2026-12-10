from pathlib import Path
import os
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent

def settings():
    # Re-read on demand so a locally entered key takes effect without a restart.
    return {**dotenv_values(ROOT / '.env'), **os.environ}

"""Central configuration. Values come from environment variables or a .env file in the project root."""
import os
from dotenv import load_dotenv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(ROOT, ".env"))

def _b(name, default): return os.getenv(name, str(default)).lower() in ("1", "true", "yes")

# --- database (MySQL by default; DB_BACKEND=sqlite is only for quick local tests) ---
DB_BACKEND = os.getenv("DB_BACKEND", "mysql").lower()
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "freightx_ai_v2")
SQLITE_PATH = os.getenv("SQLITE_PATH", os.path.join(ROOT, "freightx_v2_local.db"))

# --- security ---
JWT_SECRET = os.getenv("JWT_SECRET", "change-this-secret-in-.env")
JWT_ALGORITHM = "HS256"
TOKEN_HOURS = int(os.getenv("TOKEN_HOURS", "12"))
OWNER_EMAIL = os.getenv("OWNER_EMAIL", "owner@freightx.ai").strip().lower()
OWNER_PASSWORD = os.getenv("OWNER_PASSWORD", "Owner@12345")
OWNER_NAME = os.getenv("OWNER_NAME", "FreightX Owner")

# --- Xkai chatbot (Groq is used ONLY to phrase answers from retrieved project data) ---
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

# --- reinforcement learning ---
RL_EPSILON = float(os.getenv("RL_EPSILON", "0.25"))
RL_MIN_SAMPLES = int(os.getenv("RL_MIN_SAMPLES", "30"))
RL_MIN_IMPROVEMENT = float(os.getenv("RL_MIN_IMPROVEMENT", "0.01"))

# --- live maritime news (external sources are allowed ONLY for the news tab) ---
NEWS_TTL_MINUTES = int(os.getenv("NEWS_TTL_MINUTES", "20"))
NEWS_FEEDS = [
    ("gCaptain", "https://gcaptain.com/feed/"),
    ("Splash247", "https://splash247.com/feed/"),
    ("Hellenic Shipping News", "https://www.hellenicshippingnews.com/feed/"),
    ("The Loadstar", "https://theloadstar.com/feed/"),
    ("Safety4Sea", "https://safety4sea.com/feed/"),
    ("Port Technology International", "https://www.porttechnology.org/feed/"),
    ("Container News", "https://container-news.com/feed/"),
]

ARTIFACT_DIR = os.path.join(ROOT, "Backend", "artifacts")
KNOWLEDGE_DIR = os.path.join(ROOT, "Backend", "knowledge")
FRONTEND_DIR = os.path.join(ROOT, "Frontend")
LINEAGE = ("Freight intelligence calculated using multi-factor econometric modeling across UN Comtrade, World Bank, Baltic Exchange, "
           "RBI/EXINUS, and Major Port Traffic datasets (2018\u20132024 baseline).")

# --- recommendation profiles (explicit, configurable) ---
BALANCED_WEIGHTS = {"cost": float(os.getenv("W_COST", "0.5")), "time": float(os.getenv("W_TIME", "0.2")), "risk": float(os.getenv("W_RISK", "0.3"))}
RISK_PROFILE_COST_TOLERANCE = float(os.getenv("RISK_COST_TOLERANCE", "0.25"))   # "Lowest risk" only considers options within +25% of the cheapest feasible cost

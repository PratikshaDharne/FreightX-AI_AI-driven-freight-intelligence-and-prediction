"""Creates the MySQL database, all tables and the single owner account.
Run from the project root:   python -m Database.init_db"""
from Backend import config
from Backend.database import db
from Backend.seed_owner import ensure_owner
from Backend.services import rl_service

if __name__ == "__main__":
    db.init_schema()
    print("Tables ready in database '%s'." % (config.DB_NAME if config.DB_BACKEND == "mysql" else config.SQLITE_PATH))
    print("Owner account:", ensure_owner(), "(" + config.OWNER_EMAIL + ")")
    rl_service.ensure_initial(); print("Initial RL policy (version 0) ready.")

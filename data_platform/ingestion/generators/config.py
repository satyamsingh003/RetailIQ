import os
from pathlib import Path

import psycopg
from dotenv  import load_dotenv

PROJECT_ROOT=Path(__file__).resolve().parents[3]

load_dotenv(PROJECT_ROOT / ".env")


def get_db_connection():
    required_variables=[
        "POSTGRES_DB",
        "POSTGRES_USER",
        "POSTGRES_PASSWORD"
    ]

    missing=[
        variable for variable in required_variables if not os.getenv(variable)
    ]

    if missing:
        raise RuntimeError(
            f"Missing environment variables: {missing}"
        )

    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST","localhost"),
        port= int(os.getenv("POSTGRES_PORT","5432")),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )
import os


def get_allowed_origins() -> list[str]:
    """Return configured browser origins, with local development defaults."""
    configured_origins = os.getenv(
        "FRONTEND_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    )
    return [
        origin.strip()
        for origin in configured_origins.split(",")
        if origin.strip()
    ]


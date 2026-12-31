import logging


def show_logs() -> None:
    """Print the INFO messages of our own code. Python hides them by default."""
    logger = logging.getLogger("app")
    logger.setLevel(logging.INFO)
    if not logger.handlers:  # do not print everything twice if this is called again
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
        logger.addHandler(handler)

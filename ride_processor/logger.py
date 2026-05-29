"""Logging setup for the ride processor application."""

import logging
import sys


def setup_logger(name: str = "ride_processor", level: int = logging.INFO) -> logging.Logger:
    """Configure and return an application logger."""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(level)
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level)
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    return logger

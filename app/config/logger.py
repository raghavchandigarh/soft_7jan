import logging

LOG_FORMAT = "%(asctime)s | %(levelname)s [ %(name)s - %(funcName)s - %(lineno)d ] | %(message)s"

logging.basicConfig(
    level=logging.INFO,
    format=LOG_FORMAT,
)

def get_logger(name: str):
    return logging.getLogger(name)
import re
import unicodedata


def name_key(name: str) -> str:
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    # PyBari and Python Bari are the same community.
    return re.sub(r"[^a-z0-9]", "", ascii_name.lower().replace("python", "py"))

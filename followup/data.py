"""Load the synthetic files. Nothing here decides anything."""
import csv
import json
import os
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def load_jsonl(path):
    text = (ROOT / path).read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def load_csv(path):
    with open(ROOT / path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        # An empty source must not look like "nothing is due".
        raise ValueError(f"{path} has no rows")
    return rows


def load_config():
    config = load_json("data/config.json")
    config["reference_date"] = date.fromisoformat(config["reference_date"])
    return config


def env_value(name):
    """From the environment, otherwise from the git-ignored .env file."""
    if os.environ.get(name):
        return os.environ[name]
    path = ROOT / ".env"
    for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else []:
        key, _, value = line.partition("=")
        if key.strip() == name:
            return value.strip().strip("\"'")
    return ""

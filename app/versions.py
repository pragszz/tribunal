"""The 2 versions of the Tribunal. They differ only in who plays each participant."""

import json
from pathlib import Path

from app.participants import PARTICIPANTS

MODELS_FILE = Path(__file__).parent / "models.json"

VERSIONS = {1: "One LLM", 2: "Seven LLMs"}


def models_for(version: int, config: dict | None = None) -> dict[str, str]:
    """Return the model that plays each participant, by participant key."""
    if version not in VERSIONS:
        raise ValueError(f"There is no version {version}")
    if config is None:
        config = json.loads(MODELS_FILE.read_text("utf-8"))
    keys = [participant.key for participant in PARTICIPANTS]

    if version == 1:
        models = dict.fromkeys(keys, config["version_1"])
    else:
        models = dict(config["version_2"])
        if set(models) != set(keys):
            raise ValueError("Version 2 needs a model for each of the 7 participants")

    if not all(isinstance(model, str) and model.strip() for model in models.values()):
        raise ValueError(f"Version {version} has an empty model name")
    # "name:variant" is the same LLM as "name", served differently.
    different = {model.strip().lower().split(":")[0] for model in models.values()}
    if version == 2 and len(different) != len(keys):
        raise ValueError("Version 2 needs 7 different models")
    return models

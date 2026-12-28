"""The 2 versions: one LLM for all 7 participants, or 7 different LLMs."""

import copy
import json

import pytest

from app.participants import PARTICIPANTS
from app.versions import MODELS_FILE, models_for

KEYS = {participant.key for participant in PARTICIPANTS}
CONFIG = {
    "version_1": "lab/one",
    "version_2": {p.key: f"lab-{n}/model" for n, p in enumerate(PARTICIPANTS)},
}


@pytest.fixture
def config():
    return copy.deepcopy(CONFIG)


def test_version_1_uses_1_model_for_all_7(config):
    models = models_for(1, config)
    assert set(models) == KEYS
    assert set(models.values()) == {"lab/one"}


def test_version_2_uses_7_different_models(config):
    models = models_for(2, config)
    assert set(models) == KEYS
    assert len(set(models.values())) == 7


@pytest.mark.parametrize("same", ["lab-0/model", "LAB-0/model", "lab-0/model:free", " lab-0/model"])
def test_version_2_refuses_a_repeated_model(config, same):
    config["version_2"]["judge-c"] = same
    with pytest.raises(ValueError, match="7 different"):
        models_for(2, config)


def test_version_2_refuses_a_missing_or_unknown_participant(config):
    model = config["version_2"].pop("judge-c")
    with pytest.raises(ValueError, match="each of the 7"):
        models_for(2, config)
    config["version_2"]["judge-d"] = model
    with pytest.raises(ValueError, match="each of the 7"):
        models_for(2, config)


def test_empty_model_name_is_refused(config):
    config["version_1"] = " "
    config["version_2"]["judge-a"] = ""
    for version in (1, 2):
        with pytest.raises(ValueError, match="empty model name"):
            models_for(version, config)


@pytest.mark.parametrize("version", [0, 3])
def test_there_is_no_other_version(config, version):
    with pytest.raises(ValueError):
        models_for(version, config)


def test_configured_models_are_valid_and_from_7_companies():
    assert len(set(models_for(1).values())) == 1
    companies = {model.split("/")[0] for model in models_for(2).values()}
    assert len(companies) == 7
    assert set(json.loads(MODELS_FILE.read_text())) == {"version_1", "version_2"}

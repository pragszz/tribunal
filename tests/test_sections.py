"""Each page is split into sections. Every part must be reachable, with or without JavaScript."""

import re
from pathlib import Path

import pytest

from app.charge_sheet import FIELDS
from app.participants import ADVOCATES, JUDGES
from tests.fakes import BAD, HANG, FakeModel
from tests.test_pages import START, begin, finish, text

STATIC = Path(__file__).parent.parent / "app" / "static"


def sections(page):
    """Return the content of each section by its id."""
    parts = re.split(r'<(?:section|div)[^>]* id="([\w-]+)"[^>]* data-section>', page)
    return dict(zip(parts[1::2], parts[2::2]))


def assert_links_lead_somewhere(page):
    ids = re.findall(r' id="([\w-]+)"', page)
    assert len(ids) == len(set(ids))
    assert set(re.findall(r'href="#([\w-]+)"', page)) <= set(ids)


def test_start_page_has_an_opening_and_4_steps(site):
    page = site()[0].get("/").text
    parts = sections(page)
    assert list(parts) == ["welcome", "case", "evidence", "players", "opinion"]
    for field in FIELDS:
        assert sum(f' name="{field["name"]}"' in part for part in parts.values()) == 1
    assert 'name="version"' in parts["players"]
    assert 'name="first_verdict"' in parts["opinion"] and "Start the trial" in parts["opinion"]
    assert_links_lead_somewhere(page)


@pytest.mark.parametrize("name", ["question", "evidence_rules", "version", "first_verdict"])
def test_page_opens_at_the_first_mistake(site, name):
    page = site()[0].post("/trials", data={**START, name: ""}).text
    assert f'data-open="{name}"' in page
    assert f'id="{name}"' in page and 'id="welcome"' not in page
    assert_links_lead_somewhere(page)


def test_complete_trial_has_its_own_sections(site):
    client, store = site()
    page = text(client, finish(client, store))
    parts = sections(page)
    assert list(parts) == ["arguments", "rulings", "judgment", "charge-sheet", "again"]
    for advocate in ADVOCATES:
        assert f'id="{advocate.key}" data-live data-single>' in parts["arguments"]
    # The 3 rulings stay side by side.
    for judge in JUDGES:
        assert f'id="{judge.key}" data-live>' in parts["rulings"]
    assert_links_lead_somewhere(page)


def test_running_and_failed_trials_have_no_judgment_section(site):
    client, store = site(FakeModel(jon_snow=[HANG]))
    running = text(client, begin(client))
    client, store = site(FakeModel(judge_a=[BAD, BAD]))
    failed = text(client, finish(client, store))
    for page in (running, failed):
        assert list(sections(page))[:3] == ["arguments", "rulings", "charge-sheet"]
        assert "#judgment" not in page
        assert_links_lead_somewhere(page)


def test_without_javascript_every_section_is_shown():
    css = (STATIC / "style.css").read_text("utf-8")
    hidden = re.findall(r"([^{};]+)\{[^{}]*display: none", css)
    assert hidden
    for selectors in hidden:
        for selector in re.sub(r"/\*.*?\*/", "", selectors, flags=re.S).split(",\n"):
            assert selector.strip().startswith(".js "), selector
    assert 'classList.add("js")' in (STATIC / "sections.js").read_text("utf-8")

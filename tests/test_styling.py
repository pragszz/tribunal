"""The styling must not favour a verdict, reveal a ruling early or need an outside service."""

import re
from pathlib import Path

import pytest

from app.participants import ADVOCATES, JUDGES, PARTICIPANTS
from tests.fakes import BAD, FakeModel
from tests.test_pages import distinct_answers, finish, text

APP = Path(__file__).parent.parent / "app"
CSS = (APP / "static" / "style.css").read_text("utf-8")
EMBLEMS = (APP / "static" / "emblems.svg").read_text("utf-8")
PAGE_FILES = [*(APP / "templates").iterdir(), *(APP / "static").iterdir()]


def bench(page):
    return re.search(r'<nav class="bench".*?</nav>', page, re.S)[0]


def test_every_participant_has_an_emblem(site):
    client, store = site()
    page = text(client, finish(client, store))
    assert client.get("/static/emblems.svg").headers["content-type"].startswith("image/svg")
    for key in [p.key for p in PARTICIPANTS] + ["shield", "seal"]:
        assert f'<symbol id="{key}"' in EMBLEMS
        assert f"/static/emblems.svg#{key}" in page


@pytest.mark.parametrize("name", ["first_verdict", "final_verdict"])
def test_both_verdict_choices_have_the_same_markup(site, name):
    client, store = site()
    page = client.get("/").text if name == "first_verdict" else text(client, finish(client, store))
    options = re.findall(rf'<label class="option"><input type="radio" name="{name}".*?</label>', page)
    plain = [
        re.sub(r'value="[^"]+"|>(NOT )?JUSTIFIED<', "", option).replace(f' id="{name}"', "")
        for option in options[:2]
    ]
    assert len(plain) == 2 and plain[0] == plain[1]


def test_styling_never_depends_on_the_verdict():
    """No rule may pick out 1 verdict by its value or by its place."""
    rules = re.sub(r"/\*.*?\*/", "", CSS, flags=re.S)
    assert "JUSTIFIED" not in rules.upper()
    for selector in re.findall(r"([^{}]+)\{", rules):
        if re.search(r"\.(option|pair|verdict|before-after)\b", selector):
            assert not re.search(r":(nth|first|last)-|\[value|#", selector), selector


def test_progress_bar_shows_states_but_no_verdict(site):
    client, store = site(FakeModel(**distinct_answers()))
    shown = bench(text(client, finish(client, store)))
    assert "JUSTIFIED" not in shown
    assert re.findall(r'href="#([\w-]+)"', shown) == [p.key for p in ADVOCATES + JUDGES]
    assert shown.count(">Finished<") == 7


def test_progress_bar_names_a_failure(site):
    client, store = site(FakeModel(grey_worm=[BAD, BAD]))
    shown = bench(text(client, finish(client, store)))
    assert re.search(r'class="prosecution failed"><a href="#grey-worm">.*?>Failed<', shown, re.S)


@pytest.mark.parametrize("path", PAGE_FILES, ids=lambda path: path.name)
def test_pages_load_nothing_from_other_sites(path):
    found = re.findall(r"(?:https?:)?//[\w.-]+\.\w+[^\s\"')]*", path.read_text("utf-8"))
    assert [address for address in found if address != "http://www.w3.org/2000/svg"] == []


def test_movement_stops_for_people_who_ask_for_less():
    reduced = CSS.split("@media (prefers-reduced-motion: reduce)")[1]
    assert "animation: none !important" in reduced

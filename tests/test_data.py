import pytest

from qa_toolkit import Template

BASE = {"slug": "place", "tags": ["a"], "names": {"en": {"title": "Bay"}, "pt": {"title": "Baía"}}}


def test_changes_only_what_the_test_names() -> None:
    data = Template(BASE)(names__en__title="Cove", slug="cove")
    assert data == BASE | {
        "slug": "cove",
        "names": {"en": {"title": "Cove"}, "pt": {"title": "Baía"}},
    }


def test_payloads_never_share_state() -> None:
    template = Template(BASE)
    template()["tags"].append("b")
    template()["names"]["en"]["title"] = "changed"
    assert template() == BASE


def test_unique_fields_change_each_time_and_can_be_fixed() -> None:
    template = Template(BASE, unique={"slug": "place-{n}"})
    assert [template()["slug"], template()["slug"]] == ["place-1", "place-2"]
    assert template(slug="mine")["slug"] == "mine"


def test_without_removes_one_field() -> None:
    assert Template(BASE).without("names__pt")["names"] == {"en": {"title": "Bay"}}


@pytest.mark.parametrize("path", ["nmaes__en", "names__en__title__x", "slug__x"])
def test_a_wrong_path_fails_instead_of_adding_a_field(path: str) -> None:
    template = Template(BASE)
    with pytest.raises(KeyError):
        template(**{path: 1})
    with pytest.raises(KeyError):
        template.without(path)
    with pytest.raises(KeyError):
        Template(BASE, unique={path: "{n}"})


def test_without_needs_a_field_that_exists() -> None:
    with pytest.raises(KeyError):
        Template(BASE).without("missing")

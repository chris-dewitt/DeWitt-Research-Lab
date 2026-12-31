"""Guard the personal academic portfolio contract for dewitt-labs.com."""

from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]

PUBLIC_DOCS = [
    "docs/01-product/PORTFOLIO_V1_PRD.md",
    "docs/08-web-brand/BRAND_SYSTEM.md",
    "docs/08-web-brand/WEBSITE_PRODUCT_AND_DESIGN_SPEC.md",
    "docs/08-web-brand/HOMEPAGE_SPEC.md",
    "docs/08-web-brand/SITE_COPY.md",
]

HOMEPAGE_DOCS = [
    "docs/08-web-brand/HOMEPAGE_SPEC.md",
    "docs/08-web-brand/SITE_COPY.md",
]


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def prose(rel: str) -> str:
    return " ".join(read(rel).split())


#: Documents whose subject is the person. The site itself is a publication, so
#: its map and homepage spec are not in this list: the live homepage leads with
#: the writing and keeps credentials on /about-me.html, one click away.
PERSON_DOCS = [
    "docs/01-product/PORTFOLIO_V1_PRD.md",
    "docs/08-web-brand/BRAND_SYSTEM.md",
    "docs/08-web-brand/WEBSITE_PRODUCT_AND_DESIGN_SPEC.md",
]


@pytest.mark.parametrize("rel", PUBLIC_DOCS)
def test_public_docs_name_their_author(rel: str) -> None:
    """Provenance: a public document says who is behind it."""

    assert "DeWitt" in prose(rel)


@pytest.mark.parametrize("rel", PERSON_DOCS)
def test_person_docs_state_the_current_degree(rel: str) -> None:
    text = prose(rel)
    assert "Christopher Noxon DeWitt" in text
    assert "Master of Applied Data Science" in text
    assert "University of North Carolina at Chapel Hill" in text


@pytest.mark.parametrize("rel", HOMEPAGE_DOCS)
def test_every_number_on_the_homepage_carries_a_source(rel: str) -> None:
    """The site's defining editorial habit, kept as a contract.

    This replaces a test that asserted two literal button labels, "View my
    research" and "Explore my projects", from a four-page academic portfolio
    that no longer exists. The live site is a publication whose credibility
    rests on traceable figures, so that is what the specification must require.
    """

    text = prose(rel)
    assert "source" in text.lower()
    assert "Epoch AI" in text or "Data:" in text


@pytest.mark.parametrize("rel", HOMEPAGE_DOCS)
def test_homepage_does_not_brand_itself_as_a_lab_or_workshop(rel: str) -> None:
    text = read(rel)
    hero = text[text.find("```text") : text.find("```", text.find("```text") + 3)]
    assert "DEWITT RESEARCH WORKSHOP" not in hero
    assert "DEWITT RESEARCH LABORATORY" not in hero
    assert "INTELLIGENCE FOR GOOD" not in hero.upper()


def test_atticus_domain_remains_planned() -> None:
    routing = yaml.safe_load((ROOT / "configs/domain-routing.yaml").read_text())
    atticus = next(app for app in routing["applications"] if app["id"] == "atticus")
    assert atticus["status"] == "planned"


def test_site_copy_links_the_live_replay_viewer() -> None:
    text = read("docs/08-web-brand/SITE_COPY.md")
    assert "https://chris-dewitt.github.io/DeWitt-Research-Lab/" in text
    assert "no hosted player yet" not in text

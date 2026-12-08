from pathlib import Path

from analysis_engine.navigation import PRIMARY_NAVIGATION_GROUPS, navigation_targets

ROOT = Path(__file__).resolve().parents[1]


def test_all_navigation_targets_exist():
    for target in navigation_targets():
        assert (ROOT / target).is_file(), f"Missing navigation target: {target}"


def test_every_destination_appears_once():
    targets = navigation_targets()
    assert len(targets) == len(set(targets))


def test_all_eight_main_groups_are_named_and_nonempty():
    assert len(PRIMARY_NAVIGATION_GROUPS) == 8
    assert all(name and links for name, links in PRIMARY_NAVIGATION_GROUPS)


def test_all_pages_are_in_main_navigation():
    targets = set(navigation_targets())
    expected = {f"pages/{p.name}" for p in (ROOT / "pages").glob("*.py")}
    assert targets == expected | {"app.py"}

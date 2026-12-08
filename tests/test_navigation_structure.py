from pathlib import Path

from analysis_engine.navigation import PRIMARY_NAVIGATION_GROUPS, navigation_targets

ROOT = Path(__file__).resolve().parents[1]


def test_sidebar_uses_eight_functional_research_sections():
    expected = [
        "01 · RESEARCH WORKSPACE", "02 · DATA PREPARATION & QUALITY CONTROL",
        "03 · PHENOTYPE DISCOVERY & COMPARISON", "04 · STATISTICAL INFERENCE & RELIABILITY",
        "05 · MACHINE LEARNING & MODEL EVALUATION", "06 · LONGITUDINAL & EMITTER ANALYSIS",
        "07 · ADVANCED RESEARCH METHODS", "08 · SCIENTIFIC REPORTING & OUTPUTS",
    ]
    assert [name for name, _ in PRIMARY_NAVIGATION_GROUPS] == expected


def test_every_page_is_reachable_exactly_once_in_main_navigation():
    targets = navigation_targets()
    assert len(targets) == len(set(targets))
    expected_pages = {f"pages/{p.name}" for p in (ROOT / "pages").glob("*.py")}
    assert set(targets) == expected_pages | {"app.py"}


def test_all_navigation_targets_exist():
    for target in navigation_targets():
        assert (ROOT / target).is_file(), f"Missing navigation target: {target}"


def test_compatibility_pages_are_located_in_their_functional_sections():
    target_to_group = {
        target: group
        for group, links in PRIMARY_NAVIGATION_GROUPS
        for _, target, _ in links
    }
    assert target_to_group["pages/07_Repeatability_Reliability.py"].startswith("04 · STATISTICAL")
    assert target_to_group["pages/11_Advanced_Analysis.py"].startswith("07 · ADVANCED")
    assert target_to_group["pages/04_ML_Benchmarking.py"].startswith("05 · MACHINE LEARNING")


def test_navigation_has_no_specialist_or_legacy_catch_all_group():
    labels = [group.upper() for group, _ in PRIMARY_NAVIGATION_GROUPS]
    assert not any("SPECIALIST" in group or "LEGACY ENTRY" in group for group in labels)


def test_pages_32_and_33_render_the_shared_navigation():
    for filename in ("32_Research_Diagnostics_and_Methods.py", "33_Reliability_and_Agreement.py"):
        source = (ROOT / "pages" / filename).read_text(encoding="utf-8")
        assert "render_sidebar_navigation()" in source


def test_home_sidebar_upload_is_marked_temporary_and_can_be_saved_to_project():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "session-only until you save it to a project" in source
    assert "Save upload to active project" in source
    assert "set_workspace_query_params" in source

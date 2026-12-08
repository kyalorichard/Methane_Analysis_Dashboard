import pandas as pd
import pytest

from platform_core.workspace_session import (
    restore_workspace_selection,
    set_workspace_query_params,
)


class QueryParams(dict):
    pass


class FakeStore:
    def __init__(self):
        self.project = {"id": "project-1", "name": "Sheep methane", "species": "sheep"}
        self.df = pd.DataFrame({"AnimalID": ["A1", "A2"], "mean_methane": [12.1, 14.3]})

    def get_project(self, tenant, project_id, subject):
        assert (tenant, project_id, subject) == ("tenant-1", "project-1", "user-1")
        return self.project

    def load_dataset(self, tenant, project_id, dataset_id, subject):
        assert (tenant, project_id, dataset_id, subject) == ("tenant-1", "project-1", "dataset-1", "user-1")
        return self.df.copy(), "methane.csv", "sheep"

    def get_dataset_configuration(self, tenant, subject, project_id, dataset_id):
        return {
            "species": "sheep",
            "variable_mapping": {"animal_id": "AnimalID", "methane": "mean_methane", "stale": "removed_column"},
            "measurement_protocol": {"instrument": "GreenFeed", "units": "g/day"},
        }


def principal():
    return type("Principal", (), {"tenant_id": "tenant-1", "subject": "user-1"})()


def test_workspace_query_params_persist_project_and_dataset_selection():
    params = QueryParams()
    set_workspace_query_params(params, "project-1", "dataset-1")
    assert params == {"project_id": "project-1", "dataset_id": "dataset-1"}
    set_workspace_query_params(params, "project-1", None)
    assert params == {"project_id": "project-1"}


def test_saved_project_dataset_is_restored_into_fresh_session_state():
    params = QueryParams(project_id="project-1", dataset_id="dataset-1")
    state = {}
    changed = restore_workspace_selection(principal(), params, state, FakeStore())
    assert changed is True
    assert state["active_project_id"] == "project-1"
    assert state["active_dataset_id"] == "dataset-1"
    assert state["data_name"] == "methane.csv"
    assert state["roles"]["animal_id"] == "AnimalID"
    assert state["roles"]["methane"] == "mean_methane"
    assert "stale" not in state["roles"]
    assert state["measurement_protocol"]["instrument"] == "GreenFeed"
    assert len(state["data"]) == 2


def test_workspace_restore_is_idempotent_for_already_active_dataset():
    params = QueryParams(project_id="project-1", dataset_id="dataset-1")
    state = {"active_project_id": "project-1", "active_dataset_id": "dataset-1", "data": pd.DataFrame({"x": [1]})}
    assert restore_workspace_selection(principal(), params, state, FakeStore()) is False
    assert list(state["data"].columns) == ["x"]


def test_workspace_restore_propagates_access_failures():
    class DeniedStore(FakeStore):
        def get_project(self, *args):
            raise PermissionError("not authorized")
    with pytest.raises(PermissionError, match="not authorized"):
        restore_workspace_selection(
            principal(), QueryParams(project_id="project-1", dataset_id="dataset-1"), {}, DeniedStore()
        )


def test_switching_saved_dataset_clears_previous_dataset_analysis_results():
    params = QueryParams(project_id="project-1", dataset_id="dataset-1")
    state = {
        "active_project_id": "project-1",
        "active_dataset_id": "dataset-old",
        "data": pd.DataFrame({"old": [1]}),
        "ml_benchmark_results": {"old_result": True},
        "central_qc_report": {"old_report": True},
    }
    restore_workspace_selection(principal(), params, state, FakeStore())
    assert state["active_dataset_id"] == "dataset-1"
    assert "ml_benchmark_results" not in state
    assert "central_qc_report" not in state


def test_project_only_selection_clears_a_previously_saved_dataset():
    params = QueryParams(project_id="project-1")
    state = {
        "active_project_id": "project-1",
        "active_dataset_id": "dataset-old",
        "data": pd.DataFrame({"old": [1]}),
        "forecast_results": {"old": True},
    }
    restore_workspace_selection(principal(), params, state, FakeStore())
    assert "active_dataset_id" not in state
    assert "data" not in state
    assert "forecast_results" not in state

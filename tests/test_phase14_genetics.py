import numpy as np
import pandas as pd
import pytest

from analysis_engine.genetics import (
    validate_pedigree, numerator_relationship_matrix, genomic_relationship_matrix,
    solve_blup, build_selection_index,
)


def pedigree_fixture():
    return pd.DataFrame({
        "animal_id": ["S1", "D1", "A1", "A2"],
        "sire_id": ["", "", "S1", "S1"],
        "dam_id": ["", "", "D1", "D1"],
    })


def test_pedigree_validation_and_relationship_matrix():
    result = validate_pedigree(pedigree_fixture())
    assert result["n_animals"] == 4
    A = numerator_relationship_matrix(pedigree_fixture())
    assert A.loc["A1", "A2"] == pytest.approx(0.5)
    assert A.loc["A1", "A1"] == pytest.approx(1.0)


def test_pedigree_rejects_parent_after_offspring_and_unknown_parent():
    bad = pd.DataFrame({"animal_id":["A","S"],"sire_id":["S",""],"dam_id":["",""]})
    with pytest.raises(ValueError, match="topologically ordered"):
        validate_pedigree(bad)
    bad.loc[0, "sire_id"] = "UNKNOWN"
    with pytest.raises(ValueError, match="absent from pedigree"):
        validate_pedigree(bad)


def test_genomic_relationship_matrix_is_symmetric_and_labelled():
    g = pd.DataFrame({"animal_id":["A","B","C","D"],"s1":[0,1,2,1],"s2":[0,2,1,1],"s3":[1,0,2,1]})
    G = genomic_relationship_matrix(g)
    assert G.index.tolist() == ["A","B","C","D"]
    assert np.allclose(G, G.T)
    assert np.linalg.eigvalsh(G).min() > -1e-8


def test_blup_requires_valid_relationship_and_returns_animal_effects():
    A = numerator_relationship_matrix(pedigree_fixture())
    pheno = pd.DataFrame({"animal_id":["A1","A2","S1","D1"],"phenotype":[10,12,8,9]})
    result = solve_blup(pheno, A, variance_ratio=1.0)
    assert len(result["animal_effects"]) == 4
    assert result["method"].startswith("Henderson")
    assert "does not estimate heritability" in result["caution"]


def test_selection_index_requires_explicit_complete_ebvs():
    d = pd.DataFrame({"animal_id":["A","B"],"methane_ebv":[-1.0,0.2],"weight_ebv":[0.5,1.0]})
    result = build_selection_index(d, {"methane_ebv":-1.0,"weight_ebv":0.5})
    assert result.iloc[0]["animal_id"] == "A"
    with pytest.raises(KeyError):
        build_selection_index(d, {"milk_prediction":1.0})


def test_genetic_services_are_registered():
    from analysis_engine.service_registry import get_service, service_names
    names = set(service_names())
    required = {"validate_pedigree", "pedigree_relationship_matrix", "genomic_relationship_matrix", "conditional_blup", "selection_index"}
    assert required.issubset(names)
    for name in required:
        assert callable(get_service(name))

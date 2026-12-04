"""Pedigree/genomic relationship and BLUP utilities for methane traits.

Animal-ID random intercepts are phenotypic effects, not EBVs. These functions
require pedigree or genotype data and a user-supplied residual/genetic variance
ratio; they do not estimate heritability or variance components by themselves.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def validate_pedigree(pedigree: pd.DataFrame, animal_col: str = "animal_id",
                      sire_col: str = "sire_id", dam_col: str = "dam_id") -> dict:
    required = [animal_col, sire_col, dam_col]
    missing = [c for c in required if c not in pedigree]
    if missing:
        raise KeyError(f"Pedigree columns not found: {missing}")
    p = pedigree[required].copy()
    p[animal_col] = p[animal_col].astype(str).str.strip()
    if p[animal_col].eq("").any() or p[animal_col].duplicated().any():
        raise ValueError("Animal identifiers must be non-empty and unique.")
    for c in (sire_col, dam_col):
        p[c] = p[c].where(p[c].notna(), "").astype(str).str.strip()
        p.loc[p[c].isin(["", "0", "None", "nan", "NA"]), c] = ""
    known = set(p[animal_col])
    parents = set(p[sire_col]) | set(p[dam_col])
    missing_parents = sorted(x for x in parents - {""} if x not in known)
    if missing_parents:
        raise ValueError(f"Parent identifiers absent from pedigree: {missing_parents[:10]}")
    if (p[sire_col] == p[dam_col]).where(p[sire_col] != "", False).any():
        raise ValueError("An animal cannot have the same non-missing sire and dam.")
    order = {a: i for i, a in enumerate(p[animal_col])}
    for _, row in p.iterrows():
        for parent in (row[sire_col], row[dam_col]):
            if parent and order[parent] >= order[row[animal_col]]:
                raise ValueError("Pedigree must be topologically ordered: parents before offspring.")
    return {"pedigree": p, "n_animals": len(p), "n_founders": int(((p[sire_col] == "") & (p[dam_col] == "")).sum()),
            "n_with_sire": int((p[sire_col] != "").sum()), "n_with_dam": int((p[dam_col] != "").sum()),
            "complete_parentage": bool(((p[sire_col] != "") & (p[dam_col] != "")).all())}


def numerator_relationship_matrix(pedigree: pd.DataFrame, animal_col="animal_id",
                                  sire_col="sire_id", dam_col="dam_id") -> pd.DataFrame:
    """Henderson numerator relationship matrix A, using a validated ordered pedigree."""
    v = validate_pedigree(pedigree, animal_col, sire_col, dam_col)
    p = v["pedigree"]
    ids = p[animal_col].tolist()
    idx = {a: i for i, a in enumerate(ids)}
    A = np.zeros((len(ids), len(ids)), dtype=float)
    for i, (_, row) in enumerate(p.iterrows()):
        sire, dam = row[sire_col], row[dam_col]
        si, di = idx.get(sire), idx.get(dam)
        if si is not None:
            A[i, :i] += 0.5 * A[si, :i]
        if di is not None:
            A[i, :i] += 0.5 * A[di, :i]
        A[:i, i] = A[i, :i]
        A[i, i] = 1.0 + (0.5 * A[si, di] if si is not None and di is not None else 0.0)
    return pd.DataFrame(A, index=ids, columns=ids)


def genomic_relationship_matrix(genotypes: pd.DataFrame, animal_col="animal_id",
                                min_maf=0.01) -> pd.DataFrame:
    """VanRaden-style G from diploid 0/1/2 dosage; missing dosages are mean-imputed."""
    if animal_col not in genotypes:
        raise KeyError(f"Missing animal identifier column: {animal_col}")
    if genotypes[animal_col].isna().any() or genotypes[animal_col].astype(str).str.strip().eq("").any():
        raise ValueError("Genotype animal identifiers must be non-empty.")
    if genotypes[animal_col].astype(str).duplicated().any():
        raise ValueError("Genotype animal identifiers must be unique.")
    ids = genotypes[animal_col].astype(str).tolist()
    X = genotypes.drop(columns=[animal_col]).apply(pd.to_numeric, errors="coerce")
    if X.empty:
        raise ValueError("At least one SNP dosage column is required.")
    values = X.to_numpy(float)
    finite = values[np.isfinite(values)]
    if finite.size and not np.isin(finite, [0, 1, 2]).all():
        raise ValueError("Genotypes must use diploid allele dosages 0, 1 or 2.")
    p = X.mean(axis=0, skipna=True) / 2
    keep = p.notna() & (p >= min_maf) & (p <= 1 - min_maf)
    X = X.loc[:, keep]
    if X.shape[1] < 2:
        raise ValueError("At least two polymorphic SNPs are required after MAF filtering.")
    X = X.fillna(X.mean()).to_numpy(float)
    freq = X.mean(axis=0) / 2
    Z = X - 2 * freq
    denom = float(2 * np.sum(freq * (1 - freq)))
    if denom <= 0:
        raise ValueError("Genomic relationship scaling denominator is zero.")
    G = (Z @ Z.T) / denom
    return pd.DataFrame((G + G.T) / 2, index=ids, columns=ids)


def solve_blup(y: pd.DataFrame, relationship: pd.DataFrame, *, fixed_effects: pd.DataFrame | None = None,
               animal_col="animal_id", outcome_col="phenotype", variance_ratio=1.0) -> dict:
    """Solve single-trait Henderson MME with known lambda=sigma_e²/sigma_a².

    The returned animal effects are BLUPs conditional on the supplied relationship
    matrix and variance ratio. Variance components are not estimated here.
    """
    if not np.isfinite(variance_ratio) or variance_ratio <= 0:
        raise ValueError("variance_ratio must be a positive finite sigma_e²/sigma_a² value.")
    if not isinstance(y, pd.DataFrame):
        raise TypeError("y must be a DataFrame containing animal ID and phenotype.")
    if animal_col not in y or outcome_col not in y:
        raise KeyError("Phenotype data must contain animal ID and outcome columns.")
    d = y[[animal_col, outcome_col]].copy()
    d[outcome_col] = pd.to_numeric(d[outcome_col], errors="coerce")
    d = d.replace([np.inf, -np.inf], np.nan).dropna()
    d[animal_col] = d[animal_col].astype(str)
    ids = list(relationship.index.astype(str))
    if relationship.index.astype(str).tolist() != relationship.columns.astype(str).tolist():
        raise ValueError("Relationship matrix row and column IDs/order must match.")
    if not set(d[animal_col]).issubset(ids):
        raise ValueError("Phenotype animals are missing from the relationship matrix.")
    R = relationship.to_numpy(float)
    if R.shape[0] != R.shape[1] or not np.allclose(R, R.T, atol=1e-8):
        raise ValueError("Relationship matrix must be square and symmetric.")
    if np.linalg.eigvalsh(R).min() < -1e-7:
        raise ValueError("Relationship matrix must be positive semidefinite.")
    Ainv = np.linalg.pinv(R)
    Z = np.zeros((len(d), len(ids)))
    for r, animal in enumerate(d[animal_col]):
        Z[r, ids.index(animal)] = 1.0
    if fixed_effects is None:
        X = np.ones((len(d), 1))
        fixed_names = ["intercept"]
    else:
        fx = fixed_effects.loc[d.index].copy()
        X = np.column_stack([np.ones(len(fx)), fx.apply(pd.to_numeric, errors="coerce").to_numpy(float)])
        if not np.isfinite(X).all():
            raise ValueError("Fixed effects must be numeric and complete for phenotype rows.")
        fixed_names = ["intercept"] + list(fx.columns)
    yy = d[outcome_col].to_numpy(float)
    lhs = np.block([[X.T @ X, X.T @ Z], [Z.T @ X, Z.T @ Z + float(variance_ratio) * Ainv]])
    rhs = np.concatenate([X.T @ yy, Z.T @ yy])
    if np.linalg.matrix_rank(lhs) < lhs.shape[0]:
        raise ValueError("Mixed-model equations are rank deficient; inspect fixed effects and relationship matrix.")
    solution = np.linalg.solve(lhs, rhs)
    fixed = pd.Series(solution[:X.shape[1]], index=fixed_names, name="estimate")
    animal = pd.DataFrame({"animal_id": ids, "blup": solution[X.shape[1]:]})
    return {"fixed_effects": fixed, "animal_effects": animal, "n_records": len(d),
            "n_animals_in_relationship": len(ids), "variance_ratio": float(variance_ratio),
            "method": "Henderson mixed-model equations; supplied variance ratio",
            "caution": "BLUPs are conditional on the supplied relationship matrix and variance ratio. This function does not estimate heritability or variance components."}


def build_selection_index(ebvs: pd.DataFrame, trait_weights: dict[str, float],
                          animal_col="animal_id") -> pd.DataFrame:
    """Weighted index from validated trait EBV columns; no ML predictions accepted."""
    if animal_col not in ebvs:
        raise KeyError(f"Missing animal identifier column: {animal_col}")
    if not trait_weights or any(not np.isfinite(w) for w in trait_weights.values()):
        raise ValueError("Provide finite economic/selection weights for at least one trait.")
    missing = [c for c in trait_weights if c not in ebvs]
    if missing:
        raise KeyError(f"EBV trait columns not found: {missing}")
    out = ebvs[[animal_col] + list(trait_weights)].copy()
    for trait in trait_weights:
        out[trait] = pd.to_numeric(out[trait], errors="coerce")
    if out[list(trait_weights)].isna().any().any():
        raise ValueError("Selection index requires complete EBVs for all weighted traits.")
    out["selection_index"] = sum(out[t] * float(w) for t, w in trait_weights.items())
    return out.sort_values("selection_index", ascending=False).reset_index(drop=True)

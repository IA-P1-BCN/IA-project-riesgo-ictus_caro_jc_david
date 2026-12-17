"""Preprocesado compartido. El consumidor selecciona train ANTES de llamar a fit.

Catálogo: Kaggle/fedesoriano v1; errata Govt_jov documentada en docs/preprocesado.md.
No lee archivos, no divide datos, no entrena clasificadores ni modifica entradas.
"""

import warnings
from numbers import Real
from types import MappingProxyType

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.model_selection import KFold
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeRegressor
from sklearn.utils.validation import check_is_fitted

from src.split import SEED

CATEGORIES = MappingProxyType(
    {
        "gender": ("Female", "Male", "Other"),
        "ever_married": ("No", "Yes"),
        "work_type": ("Govt_job", "Never_worked", "Private", "Self-employed", "children"),
        "Residence_type": ("Rural", "Urban"),
        "smoking_status": ("Unknown", "formerly smoked", "never smoked", "smokes"),
    }
)
CONTINUOUS = ("age", "avg_glucose_level", "bmi")
BINARY = ("hypertension", "heart_disease")
FEATURES = (*CONTINUOUS, *BINARY, *CATEGORIES)
MIN_GROUP_SIZE = 30
MAX_LEAVES = (2, 3, 4, 5)
N_SPLITS = 5
MAE_TOLERANCE = 1e-12


def _number(value, column):
    if value is None or value is pd.NA:
        if column == "bmi":
            return np.nan
        raise ValueError(f"{column}: no admite nulos.")
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Real):
        raise ValueError(f"{column}: requiere números, no booleanos ni textos.")
    try:
        value = float(value)
    except (ValueError, OverflowError) as error:
        raise ValueError(f"{column}: requiere números finitos.") from error
    if column == "bmi" and np.isnan(value):
        return value
    if not np.isfinite(value):
        raise ValueError(f"{column}: requiere números finitos y no admite nulos.")
    if column in BINARY and value not in (0, 1):
        raise ValueError(f"{column}: debe ser 0 o 1.")
    if column == "age" and value < 0:
        raise ValueError("age: debe ser no negativa.")
    if column in ("bmi", "avg_glucose_level") and value <= 0:
        raise ValueError(f"{column}: debe ser positivo.")
    return value


def validate_predictor_value(column, value):
    """Regla por valor compartida por tablas y HTTP, sin ajustar ni leer datos."""
    if column in (*CONTINUOUS, *BINARY):
        return _number(value, column)
    if column not in CATEGORIES:
        raise ValueError("Predictor desconocido.")
    allowed = CATEGORIES[column]
    if not isinstance(value, str) or value not in allowed:
        raise ValueError(f"{column}: valores permitidos: {', '.join(allowed)}.")
    return value


def _validate(x):
    if not isinstance(x, pd.DataFrame):
        raise ValueError("La entrada debe ser un DataFrame.")
    if x.columns.has_duplicates:
        raise ValueError("No se admiten columnas duplicadas.")
    if "stroke" in x.columns:
        raise ValueError("stroke: separar el resultado de los predictores antes del ajuste.")
    missing = [name for name in FEATURES if name not in x.columns]
    if missing:
        raise ValueError(f"Faltan columnas requeridas: {', '.join(missing)}.")
    if set(x.columns) - {*FEATURES, "id"}:
        raise ValueError("No se admiten columnas adicionales, excepto id.")
    if x.empty:
        raise ValueError("La tabla está vacía.")
    data = x.loc[:, FEATURES].copy()
    for column in (*CONTINUOUS, *BINARY):
        data[column] = [validate_predictor_value(column, value) for value in data[column]]
    for column in CATEGORIES:
        for value in data[column]:
            validate_predictor_value(column, value)
    return data


def _fit_age_tree(age, bmi, leaves):
    """Devuelve solo intervalos/medianas/soportes, nunca las filas originales."""
    estimator = DecisionTreeRegressor(
        criterion="absolute_error",
        random_state=SEED,
        min_samples_leaf=MIN_GROUP_SIZE,
        max_leaf_nodes=leaves,
    )
    try:
        estimator.fit(age.reshape(-1, 1), bmi)
    except ValueError as error:
        raise ValueError(
            "age/bmi: magnitud no representable en el ajuste de intervalos."
        ) from error
    tree = estimator.tree_
    groups = []

    def visit(node, lower, upper):
        if tree.children_left[node] == tree.children_right[node]:
            groups.append(
                {
                    "lower": float(lower),
                    "upper": float(upper),
                    "median": float(tree.value[node, 0, 0]),
                    "support": int(tree.n_node_samples[node]),
                }
            )
        else:
            cut = tree.threshold[node]
            visit(tree.children_left[node], lower, cut)
            visit(tree.children_right[node], cut, upper)

    visit(0, -np.inf, np.inf)
    return tuple(groups)


def _predict_groups(age, groups):
    # Aplicar <=/> en precisión original: tree.predict convertiría edad a float32,
    # confundiendo edades inmediatamente contiguas a un corte.
    cuts = [group["upper"] for group in groups[:-1]]
    medians = np.asarray([group["median"] for group in groups])
    return medians[np.searchsorted(cuts, age, side="left")]


def _evaluate_imputers(age, bmi):
    """MAE fuera de pliegue; los IMC ocultados solo intervienen en el error."""
    errors = dict.fromkeys((1, *MAX_LEAVES), 0.0)
    for train, hidden in KFold(N_SPLITS, shuffle=True, random_state=SEED).split(age):
        errors[1] += float(np.abs(bmi[hidden] - np.median(bmi[train])).sum())
        for leaves in MAX_LEAVES:
            groups = _fit_age_tree(age[train], bmi[train], leaves)
            predicted = _predict_groups(age[hidden], groups)
            errors[leaves] += float(np.abs(bmi[hidden] - predicted).sum())
    if not all(np.isfinite(value) for value in errors.values()):
        raise ValueError("bmi: error interno no representable como número finito.")
    return {leaves: error / len(bmi) for leaves, error in errors.items()}


def _choose_max_leaves(scores):
    best = 1
    for leaves in MAX_LEAVES:
        if scores[leaves] < scores[best] - MAE_TOLERANCE:
            best = leaves
    return best


def _fit_bmi(age, bmi, strategy):
    groups = ()
    diagnostic = {
        "candidate_mae": {},
        "selected_max_leaf_nodes": 1,
        "effective_group_count": 1,
        "reason": "mediana solicitada",
        "known_count": len(bmi),
        "config": {
            "max_leaf_nodes": MAX_LEAVES,
            "min_samples_leaf": MIN_GROUP_SIZE,
            "n_splits": N_SPLITS,
            "seed": SEED,
            "mae_tolerance": MAE_TOLERANCE,
            "criterion": "absolute_error",
        },
    }
    if strategy == "age_tree":
        if len(bmi) < N_SPLITS:
            diagnostic["reason"] = "muestra insuficiente"
        else:
            scores = _evaluate_imputers(age, bmi)
            best = _choose_max_leaves(scores)
            diagnostic.update(candidate_mae=scores, selected_max_leaf_nodes=best)
            diagnostic["reason"] = "sin mejora interna"
            if best != 1:
                groups = _fit_age_tree(age, bmi, best)
                diagnostic["effective_group_count"] = len(groups) or 1
                diagnostic["reason"] = (
                    "menor MAE interno" if len(groups) > 1 else "reajuste final sin división"
                )
    return groups, diagnostic


class PatientPreprocessor(TransformerMixin, BaseEstimator):
    """Estimador clonable; medianas, codificador y escalas aprenden solo de X en fit."""

    def __init__(self, bmi_strategy="median"):
        self.bmi_strategy = bmi_strategy

    def fit(self, X, y=None):
        """Ajusta con predictores de entrenamiento; y nunca interviene en la imputación."""
        if self.bmi_strategy not in ("median", "age_tree"):
            raise ValueError("bmi_strategy: usar median o age_tree.")
        data = _validate(X)
        known = data["bmi"].notna()
        if not known.any():
            raise ValueError("bmi: se necesita al menos un IMC conocido en entrenamiento.")
        bmi_median = float(np.median(data.loc[known, "bmi"]))
        groups, diagnostic = _fit_bmi(
            data.loc[known, "age"].to_numpy(dtype=np.float64),
            data.loc[known, "bmi"].to_numpy(dtype=np.float64),
            self.bmi_strategy,
        )
        continuous = data.loc[:, CONTINUOUS].to_numpy(dtype=np.float64)
        missing = np.isnan(continuous[:, 2])
        continuous[missing, 2] = (
            _predict_groups(continuous[missing, 0], groups) if groups else bmi_median
        )
        with np.errstate(over="ignore", invalid="ignore"):
            scaler = StandardScaler().fit(continuous)
        if not all(
            np.isfinite(statistic).all() for statistic in (scaler.mean_, scaler.var_, scaler.scale_)
        ):
            raise ValueError("Escalas no finitas: magnitud numérica no representable.")
        encoder = OneHotEncoder(
            categories=[list(values) for values in CATEGORIES.values()],
            drop=None,
            handle_unknown="error",
            sparse_output=False,
            dtype=np.float32,
        ).fit(data.loc[:, list(CATEGORIES)])
        # Publicar estado completo solo al terminar: un fallo de refit no mezcla ajustes.
        self.__dict__.update(
            scaler_=scaler,
            encoder_=encoder,
            bmi_median_=bmi_median,
            bmi_strategy_=self.bmi_strategy,
            bmi_groups_=groups,
            bmi_search_=diagnostic,
            observed_categories_={name: frozenset(data[name]) for name in CATEGORIES},
            feature_names_in_=np.asarray(FEATURES, dtype=object),
            n_features_in_=len(FEATURES),
        )
        return self

    def transform(self, X):
        check_is_fitted(self, "scaler_")
        data = _validate(X)
        continuous = data.loc[:, CONTINUOUS].to_numpy(dtype=np.float64)
        missing = np.isnan(continuous[:, 2])
        continuous[missing, 2] = (
            _predict_groups(continuous[missing, 0], self.bmi_groups_)
            if self.bmi_groups_
            else self.bmi_median_
        )
        for column in CATEGORIES:
            if set(data[column]) - self.observed_categories_[column]:
                warnings.warn(
                    f"{column}: categorías permitidas no observadas en entrenamiento; "
                    "sin rendimiento acreditado para esos casos.",
                    UserWarning,
                    stacklevel=2,
                )
        with np.errstate(over="ignore", invalid="ignore"):
            result = np.column_stack(
                [
                    self.scaler_.transform(continuous),
                    data.loc[:, BINARY].to_numpy(dtype=np.float64),
                    missing.astype(np.float32),
                    self.encoder_.transform(data.loc[:, list(CATEGORIES)]),
                ]
            ).astype(np.float32)
        if not np.isfinite(result).all():
            raise ValueError("La salida no es representable como float32 finito.")
        return result

    def get_feature_names_out(self, input_features=None):
        check_is_fitted(self, "scaler_")
        if input_features is not None and list(input_features) != list(FEATURES):
            raise ValueError("input_features no coincide con los predictores del contrato.")
        return np.asarray(
            [
                *CONTINUOUS,
                *BINARY,
                "bmi_missing",
                *(
                    f"{column}__{value}"
                    for column, values in CATEGORIES.items()
                    for value in values
                ),
            ],
            dtype=object,
        )


def build_preprocessor(bmi_strategy="median"):
    """Crea un objeto NUEVO sin ajustar; ver docs/preprocesado.md."""
    return PatientPreprocessor(bmi_strategy=bmi_strategy)

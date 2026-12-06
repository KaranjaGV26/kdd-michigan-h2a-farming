from h2a_exposure.config import Config
from h2a_exposure.tabular import build_model, evaluate, feature_columns, make_sample_frame, split


def test_features_exclude_target_and_ids(config: Config) -> None:
    df = make_sample_frame(n_rows=50)
    numeric, categorical = feature_columns(df, config.tabular)
    assert "target" not in numeric + categorical
    assert "id" not in numeric + categorical
    assert categorical == ["segment"]


def test_split_is_reproducible_and_stratified(config: Config) -> None:
    df = make_sample_frame(n_rows=200)
    a = split(df, config.tabular, seed=1)
    b = split(df, config.tabular, seed=1)
    assert a[0].index.equals(b[0].index)
    assert abs(a[2].mean() - a[3].mean()) < 0.1


def test_model_beats_chance(config: Config) -> None:
    df = make_sample_frame(n_rows=600)
    X_train, X_test, y_train, y_test = split(df, config.tabular, seed=0)
    numeric, categorical = feature_columns(X_train, config.tabular)
    model = build_model(numeric, categorical, config.tabular, seed=0).fit(X_train, y_train)
    metrics = evaluate(model, X_test, y_test, "classification")
    assert metrics["roc_auc"] > 0.6

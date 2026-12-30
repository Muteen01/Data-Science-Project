# Model artifact required

Place the fitted Deliverable 2 scikit-learn pipeline here as `dropalert_model.joblib`.

The recommended joblib object is a dictionary:
```python
{
    "pipeline": fitted_pipeline,
    "feature_columns": ["Brand", "RAM_GB", "..."]
}
```
The pipeline must contain training-time preprocessing (imputation/encoding/scaling as applicable).
Only include features known at prediction time. Never include `Price_Drop_30d`, future prices,
or any value calculated from the next 30 days. This package intentionally does not invent a model
because the available dataset contains no observations and no valid target labels.

"""Exercise F: describe the groups found by a clustering model.

uv run python reports/describe_clusters.py              the registered model (latest version)
uv run python reports/describe_clusters.py RUN_ID       the model of one run (for example k=4)

Prints the clusters crossed with the month and with weekday/weekend, and saves the mean
daily profile of each cluster in reports/.
"""

import sys

import matplotlib.pyplot as plt
import mlflow
import pandas as pd

from energy_pipeline import features
from energy_pipeline.config import PROJECT_ROOT
from energy_pipeline.train import CLUSTERING_NAME, TRACKING_URI, load_hourly

mlflow.set_tracking_uri(TRACKING_URI)
if len(sys.argv) > 1:
    run_id = sys.argv[1]
    model = mlflow.sklearn.load_model(f"runs:/{run_id}/model")
    name = f"run_{run_id[:8]}"
else:
    model = mlflow.sklearn.load_model(f"models:/{CLUSTERING_NAME}/latest")
    name = "registered"

profiles = features.daily_profiles(load_hourly())
labels = pd.Series(model.predict(profiles), index=pd.to_datetime(profiles.index), name="cluster")

print("Days per cluster:")
print(labels.value_counts().sort_index().to_string())
print("\nCluster x month (number of days):")
print(pd.crosstab(labels, labels.index.month.rename("month")).to_string())
day_type = pd.Series(labels.index.day_of_week >= 5, index=labels.index).map(
    {False: "weekday", True: "weekend"}
)
print("\nCluster x weekday/weekend (share of each cluster):")
print(pd.crosstab(labels, day_type.rename("day"), normalize="index").round(2).to_string())

mean_profiles = profiles.groupby(labels.values).mean()
ax = mean_profiles.T.plot(figsize=(9, 4), marker="o", markersize=3)
ax.set_xlabel("local hour")
ax.set_ylabel("consumption / mean of the day")
ax.set_title(f"Mean daily profile of each cluster ({name})")
ax.legend(title="cluster")
plt.tight_layout()
output = PROJECT_ROOT / "reports" / f"cluster_profiles_{name}.png"
plt.savefig(output, dpi=120)
print(f"\nPlot saved to {output}")

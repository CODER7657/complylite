import numpy as np
import pandas as pd

from app.surveillance.metrics import workload_days, workload_interval, workload_summary


def test_daily_workload_keeps_ties_in_input_order():
    frame = pd.DataFrame({"trade_date": [1, 1, 1, 2], "y": [0, 1, 1, 1]}, index=[9, 2, 7, 4])
    scores = np.array([0.9, 0.9, 0.1, 0.5])
    days = workload_days(frame, scores, 1)
    assert days.to_numpy().tolist() == [[0, 2, 1], [1, 0, 0]]
    assert workload_summary(days) == {
        "total": {"found": 1, "missed": 2, "false_alarms": 1, "precision": 0.5, "recall": 1 / 3},
        "per_day": {"found": 0.5, "missed": 1, "false_alarms": 0.5, "precision": 0.5, "recall": 0.5},
    }


def test_workload_short_queue_and_day_without_true_alerts():
    frame = pd.DataFrame({"trade_date": [1, 1, 2, 3], "y": [1, 0, 0, 1]})
    days = workload_days(frame, np.array([0.5, 0, 0.3, 0]), 10, require_positive=True)
    assert days.to_numpy().tolist() == [[1, 0, 0], [0, 0, 1], [0, 1, 0]]
    assert workload_summary(days) == {
        "total": {"found": 1, "missed": 1, "false_alarms": 1, "precision": 0.5, "recall": 0.5},
        "per_day": {"found": 1 / 3, "missed": 1 / 3, "false_alarms": 1 / 3, "precision": 0.5, "recall": 0.5},
    }
    assert workload_summary(days.loc[[2]])["total"]["recall"] is None
    assert workload_summary(days.loc[[3]])["total"]["precision"] is None


def test_workload_interval_resamples_days_repeatably():
    frame = pd.DataFrame({"trade_date": [1, 2, 2], "y": [1, 0, 1]})
    days = workload_days(frame, np.array([0.5, 0.9, 0.1]), 1)
    # Drawing the first day twice gives both rates 1. Drawing the second twice gives both rates 0.
    assert workload_interval(days, seed=8) == workload_interval(days, seed=8) == {
        "precision": [0.0, 1.0], "recall": [0.0, 1.0],
    }

# Sensor retirement check

Measures what an alert list loses when one input, such as a satellite, is removed, and whether the operator's own accuracy figures show it.

## Input

One folder per split (for example a spatial-block fold), each holding `decisions.csv` (or `decisions.csv.gz`) with the columns

    run_id, alert_id, is_con, escalate

`run_id` is `method|input|order|seed`, for example `petrov_no_gates|both|stored|s0`. An alert that an input does not contain has no row under that input and counts as not escalated. `is_con` is the reference label, identical for an alert under every input.

## Run

    pip install -r requirements.txt
    python retirement_check.py example/fold0

Options: `--method`, `--full` (name of the full input), `--reduced` (one or more reduced inputs), `--orders`, `--seeds`, `--out`.

## Output (percent, mean over splits)

- own recall and precision, for the full and the reduced input, on the alerts that input contains
- recall over all conflict-related alerts
- lost: share of escalations made with the full input that the reduced input does not make
- never_seen: part of lost that the reduced input does not contain at all
- seen_flipped: lost minus never_seen
- gain: escalations made only with the reduced input, over the same denominator
- seed: lost share between two seeds of the full input

For `example/fold0` (north-east Ukraine 2022-24, one fold) the output is

    lost 40.4, never_seen 24.4, gain 7.2, seed 10.8

The paper averages per split and, for datasets with very few positives, pools alerts within the dataset.

The example labels come from the UCDP Georeferenced Event Dataset (CC BY 4.0) and NASA FIRMS detections.

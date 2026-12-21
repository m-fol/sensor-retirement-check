# Sensor retirement check

Measures what an alert list loses when one input, such as a satellite, is removed, and whether the operator's own accuracy figures show it.

## Input

One folder per split (for example a spatial-block fold), each holding `decisions.csv` or `decisions.csv.gz` with the columns

    run_id, alert_id, is_con, escalate

`run_id` is `method|input|order|seed`, for example `petrov_no_gates|both|stored|s0`. An alert that an input does not contain has no row under that input and counts as not escalated. `is_con` is the reference label, identical for an alert under every input. Without an `is_con` column the script still runs and reports the shares over all escalations; recall and precision are then left out.

## Run

    pip install -r requirements.txt
    python retirement_check.py example/fold0

Options: `--method`, `--full` (name of the full input), `--reduced` (one or more reduced inputs), `--orders`, `--seeds`, `--alerts` and `--count-col` (alert table, for the breakdown by number of detections), `--out`.

The decision files of all 70 splits used in the paper (Petrov ensemble) are in `decisions_petrov_all_splits.zip`, deposited with the plans (see the paper for the DOI). After unzipping, for example

    python retirement_check.py main/*

gives the north-east Ukraine 2022-24 row of the paper (15 splits).

## Output (percent)

- own recall and precision for the full and the reduced input, on the alerts that input contains
- recall over all conflict-related alerts
- lost: share of escalations made with the full input that the reduced input does not make
- never_seen: part of lost that the reduced input does not contain at all
- seen_flipped: lost minus never_seen
- gain: escalations made only with the reduced input, over the same denominator
- seed: lost share between two seeds of the full input

A split is dropped for both inputs when a ratio is undefined for either.

## Notes

For `example/fold0` (north-east Ukraine 2022-24, one fold) the output is lost 40.4, never_seen 24.4, gain 7.2, seed 10.8.

Values are averaged per split. The paper pools alerts within a dataset for the recall figures of datasets with very few positives (Luhansk), so those figures differ there; lost, never_seen, gain and seed match the paper for every dataset.

The example labels come from the UCDP Georeferenced Event Dataset (CC BY 4.0) and NASA FIRMS detections.

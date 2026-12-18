# Trace Ledger

Trace Ledger is a local web app in development for reviewing weekly mobile crash reports. Its goal is to group reports by underlying issue, track recurring failures across releases, and show which issues affect the most people each week.

## Reproduce the grouping baselines

Measure how often simple grouping rules combine unrelated reports or split reports that belong together. Use the labelled sample for evaluation and keep its labels out of the matching logic.

Download the ZIP from the [assignment](https://github.com/Inito-Team/hiring-assignments/blob/main/crash-report-categoriser/README.md). Copy the five extracted text files into a local folder named data at the repository root. Run the following command with Python 3.9 or newer. The evaluator uses the standard library.

    python3 evaluate.py

Each rule compares the outer exception type and a fixed number of leading JVM function names. The evaluator counts pairs of reports. Wrong pairs are unrelated reports joined together. Missed pairs are related reports split apart. This experiment assumes the labelled sample format.

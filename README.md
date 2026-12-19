# INTRUSHIELD V3

A reproducible, explainable machine-learning network intrusion detection project built exclusively on CICIDS2017.

## Scope

- CICIDS2017 only. CICIDS2018 is excluded.
- CSV-based network-flow classification; this project does not claim live packet capture.
- Train/validation/test separation and leakage checks will be documented before model selection.
- Final test data will remain untouched until the modelling methodology is locked.

## Setup (Windows PowerShell)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python setup_project.py
```

If PowerShell blocks activation, use:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Dataset

Download the official CICIDS2017 MachineLearningCSV archive from:

https://www.unb.ca/cic/datasets/ids-2017.html

Extract the CSV files directly into `data/raw/`. Do not place CICIDS2018 files here. Keep the original CSV files unchanged.

## Next step

Run the dataset inventory/audit before merging, cleaning, sampling, splitting, or training.

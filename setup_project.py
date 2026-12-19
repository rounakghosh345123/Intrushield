from pathlib import Path

FOLDERS = [
    "data/raw", "data/interim", "data/processed",
    "notebooks", "src", "models",
    "reports/figures", "reports/metrics",
    "backend", "frontend"
]

for folder in FOLDERS:
    Path(folder).mkdir(parents=True, exist_ok=True)

print("INTRUSHIELD V3 folder structure is ready.")
print("Place the original CICIDS2017 CSV files in data/raw/.")

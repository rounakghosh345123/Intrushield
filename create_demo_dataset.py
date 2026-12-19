import re
import joblib
import numpy as np
import pandas as pd

from pathlib import Path


ROOT = Path(__file__).resolve().parent

RAW_DIR = ROOT / "data" / "raw"
OUTPUT_DIR = ROOT / "data" / "demo"

MODEL_PATH = ROOT / "models" / "intrushield_v3_final.joblib"

TOTAL_ROWS = 300_000
ATTACK_ROWS = 90_000
BENIGN_ROWS = 210_000

CHUNK_SIZE = 100_000
RANDOM_STATE = 42

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

rng = np.random.default_rng(RANDOM_STATE)


def normalize_label(value):

    value = str(value).strip()

    value = value.replace("\ufffd", "-")
    value = value.replace("–", "-")
    value = value.replace("—", "-")

    value = re.sub(r"\s*-\s*", " - ", value)

    return " ".join(value.split()).casefold()


print("Loading model metadata...")

artifact = joblib.load(MODEL_PATH)

FEATURES = artifact["feature_columns"]
MODEL_CLASSES = artifact["classes"]

class_lookup = {
    normalize_label(label): label
    for label in MODEL_CLASSES
}

print("Features:", len(FEATURES))
print("Supported classes:", len(MODEL_CLASSES))


if not RAW_DIR.exists():
    raise FileNotFoundError("data/raw directory not found.")

csv_files = sorted(RAW_DIR.rglob("*.csv"))

if not csv_files:
    raise FileNotFoundError("No CSV files found inside data/raw.")


print("\nSource files found:")

for file in csv_files:
    print("-", file.name)


benign_reservoir = pd.DataFrame()
attack_reservoir = pd.DataFrame()

benign_seen = 0
attack_seen = 0


def update_reservoir(current, incoming, limit):

    if incoming.empty:
        return current

    incoming = incoming.copy()

    incoming["_priority"] = rng.random(len(incoming))

    combined = pd.concat(
        [current, incoming],
        ignore_index=True
    )

    if len(combined) > limit:

        combined = combined.nsmallest(
            limit,
            "_priority"
        )

    return combined


print("\nScanning source datasets...")


for file in csv_files:

    print("\nProcessing:", file.name)

    reader = pd.read_csv(
        file,
        chunksize=CHUNK_SIZE,
        low_memory=False,
        encoding="utf-8-sig"
    )

    for chunk in reader:

        chunk.columns = [
            str(column).strip()
            for column in chunk.columns
        ]

        label_column = next(
            (
                column for column in chunk.columns
                if column.casefold() == "label"
            ),
            None
        )

        if label_column is None:
            print("Skipping file without Label column:", file.name)
            break

        missing = [
            feature for feature in FEATURES
            if feature not in chunk.columns
        ]

        if missing:
            raise ValueError(
                f"{file.name} is missing model features: {missing[:10]}"
            )

        # Keep exactly the model features and ground-truth label.
        sample = chunk[FEATURES].copy()

        raw_labels = chunk[label_column].astype("string").str.strip()

        normalized = raw_labels.map(
            lambda x: normalize_label(x) if pd.notna(x) else None
        )

        sample["Label"] = normalized.map(class_lookup)

        # Ignore unsupported classes and missing labels.
        sample = sample.dropna(subset=["Label"])

        # Separate benign and attack records.
        benign = sample[
            sample["Label"].map(normalize_label) == "benign"
        ]

        attacks = sample[
            sample["Label"].map(normalize_label) != "benign"
        ]

        benign_seen += len(benign)
        attack_seen += len(attacks)

        benign_reservoir = update_reservoir(
            benign_reservoir,
            benign,
            BENIGN_ROWS
        )

        attack_reservoir = update_reservoir(
            attack_reservoir,
            attacks,
            ATTACK_ROWS
        )

    print(
        "Available so far:",
        f"Benign={benign_seen:,}",
        f"Attacks={attack_seen:,}"
    )


print("\nChecking sample availability...")

if len(benign_reservoir) < BENIGN_ROWS:
    raise RuntimeError(
        f"Only {len(benign_reservoir):,} benign rows available; "
        f"{BENIGN_ROWS:,} required."
    )

if len(attack_reservoir) < ATTACK_ROWS:
    raise RuntimeError(
        f"Only {len(attack_reservoir):,} attack rows available; "
        f"{ATTACK_ROWS:,} required."
    )


print("\nCombining samples...")

final_df = pd.concat(
    [
        benign_reservoir,
        attack_reservoir
    ],
    ignore_index=True
)

final_df = final_df.drop(columns=["_priority"])

# Shuffle the complete dataset.
final_df = final_df.sample(
    frac=1,
    random_state=RANDOM_STATE
).reset_index(drop=True)


print("\nFinal dataset shape:", final_df.shape)

print("\nFinal label distribution:")

print(
    final_df["Label"].value_counts()
)

print("\nBinary distribution:")

benign_count = (
    final_df["Label"].map(normalize_label) == "benign"
).sum()

attack_count = TOTAL_ROWS - benign_count

print("Benign:", benign_count)
print("Attacks:", attack_count)

print(
    "Attack percentage:",
    round(attack_count / TOTAL_ROWS * 100, 2),
    "%"
)


# Save normal CSV for direct application testing.
csv_path = OUTPUT_DIR / "intrushield_demo_300k.csv"

final_df.to_csv(
    csv_path,
    index=False
)

# Save compressed copy for repository distribution.
gzip_path = OUTPUT_DIR / "intrushield_demo_300k.csv.gz"

final_df.to_csv(
    gzip_path,
    index=False,
    compression="gzip"
)


print("\nDATASET CREATION COMPLETED")

print("CSV:", csv_path)
print("CSV size:", round(csv_path.stat().st_size / (1024 ** 2), 2), "MB")

print("Compressed:", gzip_path)
print("GZIP size:", round(gzip_path.stat().st_size / (1024 ** 2), 2), "MB")
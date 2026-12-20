import json
import json
import os
import re
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from flask import Flask, jsonify, request, send_file, send_from_directory
from werkzeug.utils import secure_filename


BASE = Path(__file__).resolve().parent.parent

MODEL_PATH = BASE / "models" / "intrushield_v3_final.joblib"
META_PATH = BASE / "models" / "model_metadata.json"

MAX_MB = int(os.environ.get("INTRUSHIELD_MAX_UPLOAD_MB", "250"))
CHUNK_SIZE = int(os.environ.get("INTRUSHIELD_CHUNK_SIZE", "100000"))
PREVIEW_LIMIT = 100

RESULTS_DIR = Path(tempfile.gettempdir()) / "intrushield_results"
RESULTS_DIR.mkdir(exist_ok=True)

MODEL = None
IMPUTER = None
FEATURES = []
CLASSES = {}
META = {}
MODEL_NAME = "INTRUSHIELD V3"

app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = MAX_MB * 1024 * 1024


def load_artifact():

    if not MODEL_PATH.exists():
        raise FileNotFoundError("Model artifact not found.")

    artifact = joblib.load(MODEL_PATH)

    metadata = {}

    if META_PATH.exists():
        metadata = json.loads(META_PATH.read_text(encoding="utf-8"))

    if isinstance(artifact, dict):

        model = artifact.get("model")

        if model is None:
            model = artifact.get("pipeline")

        imputer = artifact.get("imputer")

        features = artifact.get("feature_columns")

        if features is None:
            features = artifact.get("feature_names")

        saved_classes = artifact.get("classes")

        model_name = artifact.get(
            "model_name",
            "HistGradientBoostingClassifier"
        )

        metadata = {**metadata, **artifact}

    else:

        model = artifact
        imputer = None
        features = None
        saved_classes = None
        model_name = type(model).__name__

    if model is None:
        raise RuntimeError("Model object could not be extracted.")

    if features is None:
        features = metadata.get("feature_columns")

    if features is None:
        features = metadata.get("feature_names")

    if features is None:
        features = list(
            getattr(model, "feature_names_in_", [])
        )

    if not features:
        raise RuntimeError("Feature column information is missing.")

    features = [str(feature) for feature in features]

    model_classes = list(model.classes_)

    if saved_classes is not None:

        if isinstance(saved_classes, dict):

            class_mapping = {
                str(key): str(value)
                for key, value in saved_classes.items()
            }

        else:

            saved_classes = list(saved_classes)

            if len(saved_classes) != len(model_classes):
                raise RuntimeError(
                    "Saved class list does not match model classes."
                )

            class_mapping = {
                str(index): str(label)
                for index, label in enumerate(saved_classes)
            }

    else:

        class_mapping = {
            str(index): str(label)
            for index, label in enumerate(model_classes)
        }

    return model, imputer, features, class_mapping, metadata, model_name


try:

    (
        MODEL,
        IMPUTER,
        FEATURES,
        CLASSES,
        META,
        MODEL_NAME
    ) = load_artifact()

    print("INTRUSHIELD model loaded successfully.")
    print("Model:", MODEL_NAME)
    print("Features:", len(FEATURES))
    print("Classes:", len(CLASSES))
    print("Imputer available:", IMPUTER is not None)

    LOAD_ERROR = None

except Exception as error:

    print("Model loading failed:", error)

    LOAD_ERROR = "Model failed to load."


def error_response(message, code=400, **extra):

    return jsonify({
        "success": False,
        "error": message,
        **extra
    }), code


@app.errorhandler(413)
def file_too_large(_):

    return error_response(
        f"File exceeds the {MAX_MB} MB upload limit.",
        413
    )


@app.get("/health")
def health():

    loaded = MODEL is not None

    response = jsonify({
        "status": "ok" if loaded else "error",
        "model_loaded": loaded,
        "model_name": MODEL_NAME,
        "features": len(FEATURES) if loaded else None,
        "classes": len(CLASSES) if loaded else None,
        "max_upload_mb": MAX_MB
    })
    return response, 200 if loaded else 503


@app.get("/model-info")
def model_info():

    if MODEL is None:
        return error_response(
            LOAD_ERROR or "Model not loaded.",
            503
        )

    return jsonify({
        "model_name": MODEL_NAME,
        "classification": "Multiclass",
        "dataset": "CICIDS2017",
        "framework": "Scikit-learn",
        "backend": "Flask",
        "feature_names": FEATURES,
        "class_mapping": CLASSES,
        "max_upload_mb": MAX_MB
    })


@app.post("/predict")
def predict():

    if MODEL is None:
        return error_response(
            LOAD_ERROR or "Model not loaded.",
            503
        )

    uploaded_file = request.files.get("file")

    if not uploaded_file or not uploaded_file.filename:
        return error_response("No file uploaded.")

    filename = secure_filename(uploaded_file.filename)

    if not filename.lower().endswith(".csv"):
        return error_response("Only CSV files are accepted.")

    start_time = time.perf_counter()

    result_id = uuid.uuid4().hex
    output_path = RESULTS_DIR / f"{result_id}.csv"

    distribution = {}
    predictions_preview = []

    total_rows = 0
    probability_sum = 0.0
    invalid_cells = 0

    try:

        with tempfile.TemporaryDirectory() as temp_dir:

            input_path = Path(temp_dir) / "input.csv"

            uploaded_file.save(input_path)

            reader = pd.read_csv(
                input_path,
                chunksize=CHUNK_SIZE,
                low_memory=False,
                skipinitialspace=True
            )

            first_chunk = True

            for chunk in reader:

                chunk.columns = [
                    str(column).lstrip("\ufeff").strip()
                    for column in chunk.columns
                ]

                if first_chunk:

                    missing_features = [
                        feature
                        for feature in FEATURES
                        if feature not in chunk.columns
                    ]

                    if missing_features:

                        return error_response(
                            "CSV is missing required model features.",
                            missing_features=missing_features
                        )

                    first_chunk = False

                X = chunk[FEATURES].copy()

                X = X.apply(
                    pd.to_numeric,
                    errors="coerce"
                )

                X = X.replace(
                    [np.inf, -np.inf],
                    np.nan
                )

                invalid_cells += int(
                    X.isna().sum().sum()
                )

                # Apply the saved training imputer when available.
                if IMPUTER is not None:

                    X_processed = IMPUTER.transform(X)

                else:

                    X_processed = X

                probabilities = MODEL.predict_proba(
                    X_processed
                )

                predicted_indices = probabilities.argmax(axis=1)

                model_classes = np.asarray(MODEL.classes_)

                predicted_ids = model_classes[predicted_indices]

                confidence = probabilities.max(axis=1)

                labels = []

                for class_id in predicted_ids:

                    class_key = str(class_id)

                    if class_key in CLASSES:
                        labels.append(CLASSES[class_key])

                    else:
                        labels.append(class_key)

                statuses = [
                    "SAFE" if label.upper() == "BENIGN" else "ATTACK"
                    for label in labels
                ]

                output = chunk.copy()

                output["Predicted_Label"] = labels
                output["Confidence"] = np.round(confidence, 6)
                output["Status"] = statuses

                output.to_csv(
                    output_path,
                    mode="a",
                    header=(total_rows == 0),
                    index=False
                )

                for label in labels:

                    distribution[label] = (
                        distribution.get(label, 0) + 1
                    )

                if len(predictions_preview) < PREVIEW_LIMIT:

                    preview_df = pd.DataFrame({
                        "record": np.arange(
                            total_rows + 1,
                            total_rows + len(chunk) + 1
                        ),
                        "predicted_class": labels,
                        "probability": np.round(confidence, 6),
                        "status": statuses
                    })

                    remaining = (
                        PREVIEW_LIMIT - len(predictions_preview)
                    )

                    predictions_preview.extend(
                        preview_df.head(remaining).to_dict("records")
                    )

                total_rows += len(chunk)

                probability_sum += float(
                    confidence.sum()
                )

        if total_rows == 0:

            output_path.unlink(missing_ok=True)

            return error_response(
                "The CSV contains no data rows."
            )

    except pd.errors.EmptyDataError:

        output_path.unlink(missing_ok=True)

        return error_response("The CSV file is empty.")

    except pd.errors.ParserError:

        output_path.unlink(missing_ok=True)

        return error_response(
            "The CSV could not be parsed. Check its format."
        )

    except UnicodeDecodeError:

        output_path.unlink(missing_ok=True)

        return error_response(
            "The CSV encoding could not be read."
        )

    except Exception:

        app.logger.exception("Prediction failed.")

        output_path.unlink(missing_ok=True)

        return error_response(
            "Prediction failed. Check the model and CSV feature compatibility.",
            500
        )

    benign_count = sum(
        count
        for label, count in distribution.items()
        if label.upper() == "BENIGN"
    )

    attack_count = total_rows - benign_count

    processing_time = round(
        time.perf_counter() - start_time,
        3
    )

    return jsonify({

        "success": True,

        "filename": filename,

        "rows_analyzed": total_rows,

        "benign_count": benign_count,

        "attack_count": attack_count,

        "average_probability": probability_sum / total_rows,

        "distribution": distribution,

        "invalid_cells_passed_as_nan": invalid_cells,

        "processing_time_seconds": processing_time,

        "completed_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "model_name": MODEL_NAME,

        "result_id": result_id,

        "predictions": predictions_preview,

        "preview_limit": PREVIEW_LIMIT

    })


@app.get("/download/<result_id>")
def download(result_id):

    if not re.fullmatch(r"[0-9a-f]{32}", result_id):
        return error_response("Invalid result ID.", 404)

    output_path = RESULTS_DIR / f"{result_id}.csv"

    if not output_path.exists():
        return error_response(
            "Prediction file not found. Run the analysis again.",
            404
        )

    return send_file(
        output_path,
        as_attachment=True,
        download_name="intrushield_predictions.csv",
        mimetype="text/csv"
    )


@app.get("/")
def index():

    return send_from_directory(
        BASE / "frontend",
        "index.html"
    )


@app.get("/<path:filename>")
def static_files(filename):

    if filename not in ("style.css", "script.js"):
        return error_response("Not found.", 404)

    return send_from_directory(
        BASE / "frontend",
        filename
    )


if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
import json
import os
import re
import tempfile
import threading
import time
import uuid
from contextlib import ExitStack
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
CHUNK_SIZE = int(os.environ.get("INTRUSHIELD_CHUNK_SIZE", "5000"))
RESULT_TTL_SECONDS = int(os.environ.get("INTRUSHIELD_RESULT_TTL_SECONDS", "86400"))
PREVIEW_LIMIT = 100

RESULTS_DIR = Path(tempfile.gettempdir()) / "intrushield_results"
RESULTS_DIR.mkdir(exist_ok=True)
ACTIVE_RESULTS = set()
RESULTS_LOCK = threading.Lock()
INFERENCE_LOCK = threading.Lock()

MODEL = None
IMPUTER = None
FEATURES = []
CLASSES = {}
META = {}
MODEL_NAME = "INTRUSHIELD V3"

app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = MAX_MB * 1024 * 1024

if CHUNK_SIZE <= 0:
    raise ValueError("INTRUSHIELD_CHUNK_SIZE must be a positive integer.")
if RESULT_TTL_SECONDS <= 0:
    raise ValueError("INTRUSHIELD_RESULT_TTL_SECONDS must be a positive integer.")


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

    model_feature_count = getattr(model, "n_features_in_", None)
    if model_feature_count is not None and int(model_feature_count) != len(features):
        raise RuntimeError("Saved feature schema does not match model input width.")

    imputer_feature_count = getattr(imputer, "n_features_in_", None)
    if imputer_feature_count is not None and int(imputer_feature_count) != len(features):
        raise RuntimeError("Saved feature schema does not match imputer input width.")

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


def cleanup_expired_results(now=None):

    cutoff = (time.time() if now is None else now) - RESULT_TTL_SECONDS
    removed = 0

    with RESULTS_LOCK:
        for result_path in RESULTS_DIR.glob("*.csv"):
            if result_path.stem in ACTIVE_RESULTS:
                continue

            try:
                if result_path.stat().st_mtime < cutoff:
                    result_path.unlink()
                    removed += 1
            except FileNotFoundError:
                continue
            except OSError:
                app.logger.warning("Unable to remove an expired prediction result file.")

    if removed:
        app.logger.info("Removed %d expired prediction result file(s).", removed)


def remove_result_file(result_path):

    try:
        result_path.unlink(missing_ok=True)
    except OSError:
        app.logger.warning("Unable to remove a failed prediction result file.")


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
    with RESULTS_LOCK:
        ACTIVE_RESULTS.add(result_id)

    distribution = {}
    predictions_preview = []

    total_rows = 0
    probability_sum = 0.0
    invalid_cells = 0
    chunk_number = 0
    inference_lock_acquired = False

    try:
        INFERENCE_LOCK.acquire()
        inference_lock_acquired = True

        with ExitStack() as cleanup_stack:

            temp_dir = cleanup_stack.enter_context(
                tempfile.TemporaryDirectory()
            )
            input_path = Path(temp_dir) / "input.csv"

            uploaded_file.save(input_path)
            file_size = input_path.stat().st_size
            app.logger.info("CSV upload accepted (file_bytes=%d).", file_size)
            cleanup_expired_results()

            reader = pd.read_csv(
                input_path,
                chunksize=CHUNK_SIZE,
                low_memory=False,
                skipinitialspace=True
            )
            cleanup_stack.callback(reader.close)

            first_chunk = True
            model_classes = np.asarray(MODEL.classes_)

            for chunk in reader:
                chunk_started = time.perf_counter()
                chunk_number += 1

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

                # Select in artifact order; never include CSV labels or extra columns.
                features = chunk.loc[:, FEATURES].apply(
                    pd.to_numeric,
                    errors="coerce"
                )
                features.replace([np.inf, -np.inf], np.nan, inplace=True)

                invalid_cells += int(
                    features.isna().sum().sum()
                )

                # Apply the saved training imputer when available.
                if IMPUTER is not None:

                    model_input = IMPUTER.transform(features)

                else:

                    model_input = features

                probabilities = MODEL.predict_proba(
                    model_input
                )

                predicted_indices = probabilities.argmax(axis=1)
                predicted_ids = model_classes[predicted_indices]
                confidence = probabilities.max(axis=1)

                labels = [
                    CLASSES.get(str(class_id), str(class_id))
                    for class_id in predicted_ids
                ]
                statuses = [
                    "SAFE" if label.upper() == "BENIGN" else "ATTACK"
                    for label in labels
                ]
                rounded_confidence = np.round(confidence, 6)

                chunk["Predicted_Label"] = labels
                chunk["Confidence"] = rounded_confidence
                chunk["Status"] = statuses

                chunk.to_csv(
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

                    remaining = (
                        PREVIEW_LIMIT - len(predictions_preview)
                    )

                    preview_rows = min(remaining, len(chunk))
                    predictions_preview.extend(
                        {
                            "record": total_rows + row_index + 1,
                            "predicted_class": labels[row_index],
                            "probability": float(rounded_confidence[row_index]),
                            "status": statuses[row_index]
                        }
                        for row_index in range(preview_rows)
                    )

                total_rows += len(chunk)

                probability_sum += float(
                    confidence.sum()
                )

                app.logger.info(
                    "Processed inference chunk %d (chunk_rows=%d, rows_processed=%d, duration_seconds=%.3f).",
                    chunk_number,
                    len(chunk),
                    total_rows,
                    time.perf_counter() - chunk_started
                )

                del chunk, features, model_input, probabilities
                del predicted_indices, predicted_ids, confidence, rounded_confidence
                del labels, statuses

        if total_rows == 0:

            remove_result_file(output_path)

            return error_response(
                "The CSV contains no data rows."
            )

    except pd.errors.EmptyDataError:

        app.logger.warning("CSV inference rejected: empty CSV.")
        remove_result_file(output_path)

        return error_response("The CSV file is empty.")

    except pd.errors.ParserError:

        app.logger.warning("CSV inference rejected: CSV parser error.")
        remove_result_file(output_path)

        return error_response(
            "The CSV could not be parsed. Check its format."
        )

    except UnicodeDecodeError:

        app.logger.warning("CSV inference rejected: unsupported encoding.")
        remove_result_file(output_path)

        return error_response(
            "The CSV encoding could not be read."
        )

    except Exception as error:

        app.logger.error(
            "CSV inference failed (exception=%s, chunks=%d, rows_processed=%d, duration_seconds=%.3f).",
            type(error).__name__,
            chunk_number,
            total_rows,
            time.perf_counter() - start_time
        )

        remove_result_file(output_path)

        return error_response(
            "Prediction failed. Check the model and CSV feature compatibility.",
            500
        )
    finally:
        with RESULTS_LOCK:
            ACTIVE_RESULTS.discard(result_id)
        if inference_lock_acquired:
            INFERENCE_LOCK.release()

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

    app.logger.info(
        "Prediction completed (rows=%d, chunks=%d, duration_seconds=%.3f).",
        total_rows,
        chunk_number,
        processing_time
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

    with RESULTS_LOCK:
        if not output_path.exists():
            return error_response(
                "Prediction file not found. Run the analysis again.",
                404
            )
        ACTIVE_RESULTS.add(result_id)

    try:
        response = send_file(
            output_path,
            as_attachment=True,
            download_name="intrushield_predictions.csv",
            mimetype="text/csv"
        )
    except Exception:
        with RESULTS_LOCK:
            ACTIVE_RESULTS.discard(result_id)
        raise

    response.call_on_close(lambda: release_active_result(result_id))
    return response


def release_active_result(result_id):

    with RESULTS_LOCK:
        ACTIVE_RESULTS.discard(result_id)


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
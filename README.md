# INTRUSHIELD V3

INTRUSHIELD V3 is a research-oriented, multiclass network intrusion detection project. Its web interface classifies **uploaded, pre-recorded flow CSVs** with the saved model; it does not capture packets or monitor live traffic.

## Verified project scope

- Dataset: CICIDS2017. CICIDS2018 is excluded.
- Saved estimator: `HistGradientBoostingClassifier`, with a training-fitted median imputer in the saved bundle.
- Model input: the exact **69 feature names** in `models/model_metadata.json`; the model covers **12 classes** listed there. The saved model and feature schema are retained as-is.
- The model metadata records scikit-learn 1.9.1. Install that version when loading the serialized model.
- The checked-in evaluation files describe held-out and cross-validation experiments. They are not predictions or performance measurements for a user's uploaded file. The ordinary split does not establish generalization to unseen attack-capture campaigns; see `reports/metrics/classification_scope.json` and the evaluation notebooks.
- The repository includes `data/demo/intrushield_demo_300k.csv.gz`. Raw CICIDS2017 source files are not included; obtain the official data separately if you intend to rerun the research notebooks.

## Install and run (Windows PowerShell)

Use Python 3.11 and run from the repository root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python backend\app.py
```

Open `http://127.0.0.1:5000`. The app loads `models\intrushield_v3_final.joblib` at startup. The Flask development server binds to localhost; it is not configured as a production deployment.

## Deploy to Render

The repository includes a Render Blueprint in `render.yaml`. After the deployment branch is pushed, open the [Render Blueprint deployment page](https://render.com/deploy?repo=https://github.com/rounakghosh345123/Intrushield/tree/rounakghosh345123-intrushield-v3-redesign) and connect your Render account. Review the service settings and create the web service. Render builds with the pinned Python dependencies, starts Gunicorn, and checks `/health`; a missing model causes the health check to fail.

The Blueprint uses Render's free web-service plan, which can sleep when idle. Its temporary filesystem is not durable, so generated prediction downloads may disappear after a restart. The service keeps the 250 MB upload limit and processes 5,000 rows per chunk by default; `INTRUSHIELD_CHUNK_SIZE` can be set to another positive value. Inference requests are serialized in the single application process to avoid simultaneous model working sets; requests wait synchronously rather than using a task queue. Larger chunks or model loading alongside other services may still exceed the free instance's memory.

**Public-service notice:** Render web services are reachable on the internet. This application does not implement user authentication or rate limiting. Do not upload sensitive traffic records or expose the service to untrusted users without adding appropriate access controls and operational safeguards.

To extract the bundled compressed demo CSV from PowerShell:

```powershell
python -c "import gzip, shutil; src = r'data\demo\intrushield_demo_300k.csv.gz'; dst = r'data\demo\intrushield_demo_300k.csv'; shutil.copyfileobj(gzip.open(src, 'rb'), open(dst, 'wb'))"
```

Choose the extracted `.csv` in **Analyze Traffic**. The browser checks the header against the live model schema before submission. The server validates it again.

## CSV inference and API

- `GET /health` reports whether the model loaded, its feature/class counts, and the upload limit.
- `GET /model-info` returns the model name, exact feature names, class mapping, and dataset metadata.
- `POST /predict` accepts a multipart upload with field name `file`. CSVs are processed in chunks of 5,000 rows by default (`INTRUSHIELD_CHUNK_SIZE`), with a 250 MB upload limit. Numeric conversion failures and infinite values become missing values; the saved imputer is applied as fitted when present.
- The response includes aggregate predicted class counts, mean top-class probability (not calibrated confidence), processing metadata, a preview of at most 100 records, and a result ID.
- `GET /download/<result_id>` downloads the full analyzed CSV, including the original columns and appended prediction fields. Result files are temporary local artifacts; files older than 24 hours are removed at the start of a subsequent upload, without removing results being generated or downloaded. Run the analysis again if a result is no longer available.
- **Reports** exports a summary and a Markdown analysis report from the latest successful response. No ground-truth labels are inferred from predictions.

Input CSVs must contain all 69 model feature columns with their exact names. Additional columns, including a label column, are not model inputs. The app does not score a user's data against ground truth.

## Tests

From the repository root, run the focused API contract tests:

```powershell
python -m unittest discover -s tests -v
```

The tests use a small deterministic test estimator and do not retrain or modify the saved model.

## Research and operational limitations

- Evaluation is based on CICIDS2017; real-world traffic and unseen capture scenarios may behave differently. See `reports/metrics/final_evaluation.json`, `reports/metrics/five_fold_cv_summary.json`, and the notebooks for methodology and scope.
- Mean top-class probability is a model output, not a calibrated confidence or security verdict. Review flagged traffic with independent evidence.
- The application handles flow-feature CSVs, not raw packet captures, and has no live-capture capability.
- Uploaded data is processed locally by the Flask service. Full prediction exports are written to the operating system's temporary directory and are not a durable report archive.

## Research workflow

The notebooks document data audit, preprocessing, feature schema construction, model experiments, and evaluation. Place the original CICIDS2017 CSVs in `data\raw\` before rerunning data preparation. Do not mix in CICIDS2018 data or overwrite the checked-in final model as part of routine inference.

<div align="center">

# 🛡️ INTRUSHIELD V3

### Machine Learning–Based Network Intrusion Detection System

*Multiclass classification of network flows on CICIDS2017 — packaged as a deployable Flask dashboard.*

<br>

INTRUSHIELD V3 is a research-oriented, multiclass network intrusion detection project. Its web interface classifies **uploaded, pre-recorded flow CSVs** with the saved model; it does not capture packets or monitor live traffic.

## Verified project scope

- Dataset: CICIDS2017. CICIDS2018 is excluded.
- Saved estimator: `HistGradientBoostingClassifier`, with a training-fitted median imputer in the saved bundle.
- Model input: the exact **69 feature names** in `models/model_metadata.json`; the model covers **12 classes** listed there. The saved model and feature schema are retained as-is.
- The model metadata records scikit-learn 1.9.1. Install that version when loading the serialized model.
- The checked-in evaluation files describe held-out and cross-validation experiments. They are not predictions or performance measurements for a user's uploaded file. The ordinary split does not establish generalization to unseen attack-capture campaigns; see `reports/metrics/classification_scope.json` and the evaluation notebooks.
- The repository includes `data/demo/intrushield_demo_300k.csv.gz`. Raw CICIDS2017 source files are not included; obtain the official data separately if you intend to rerun the research notebooks.

[![Live Demo](https://img.shields.io/badge/Live_Demo-Render-46E3B7?style=for-the-badge&logo=render&logoColor=white)](https://intrushieldupdated.onrender.com/)
[![GitHub](https://img.shields.io/badge/GitHub-Repository-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/rounakghosh345123/Intrushield)

![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-HistGradientBoosting-F7931E?style=flat-square&logo=scikitlearn&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Backend-000000?style=flat-square&logo=flask&logoColor=white)
![Gunicorn](https://img.shields.io/badge/Gunicorn-WSGI-499848?style=flat-square&logo=gunicorn&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-Data-150458?style=flat-square&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-Numerics-013243?style=flat-square&logo=numpy&logoColor=white)
![SciPy](https://img.shields.io/badge/SciPy-Scientific-8CAAE6?style=flat-square&logo=scipy&logoColor=white)
![Dataset](https://img.shields.io/badge/Dataset-CICIDS2017-informational?style=flat-square)

<br>

| 🎯 Classes | 🧬 Input Features | 🏆 Held-out Accuracy | ⚖️ Balanced Accuracy | 🎚️ Macro F1 |
|:---:|:---:|:---:|:---:|:---:|
| **12** | **69** | **99.87%** | **91.83%** | **90.33%** |

</div>

---

## 📑 Table of Contents

- [Live Application](#-live-application)
- [Application Walkthrough](#-application-walkthrough)
- [Project Overview](#-project-overview)
- [Key Features](#-key-features)
- [Technical Architecture](#-technical-architecture)
- [Dataset](#-dataset)
- [Data Audit & Preprocessing](#-data-audit--preprocessing)
- [Model Development](#-model-development)
- [Model Evaluation](#-model-evaluation)
- [Research Visualisations](#-research-visualisations)
- [Repository Structure](#-repository-structure)
- [Installation & Local Execution](#-installation--local-execution)
- [Demo Dataset](#-demo-dataset)
- [Limitations](#-limitations)
- [Future Work](#-future-work)
- [References](#-references)
- [Author](#-author)

---

## 🌐 Live Application

<div align="center">

### 👉 **[intrushieldupdated.onrender.com](https://intrushieldupdated.onrender.com/)** 👈

</div>

Upload a **network-flow CSV** and explore the multiclass classification results through an interactive dashboard: prediction summaries, threat distribution and downloadable per-flow predictions.

> [!NOTE]
> The application is hosted on a free Render instance. After a period of inactivity the service may sleep, so the **first request can take a while to wake up**. Subsequent requests are fast.

> [!IMPORTANT]
> INTRUSHIELD analyses **uploaded CSV files** of network-flow records. It does **not** capture live packets and is **not** a real-time network monitor.

---

## 🖼️ Application Walkthrough

<table>
  <tr>
    <td align="center" width="50%">
      <img src="screenshots/img1.png" alt="INTRUSHIELD dashboard overview" width="100%"><br>
      <sub><b>1 · Dashboard overview</b> — summary cards and threat breakdown for an analysed CSV.</sub>
    </td>
    <td align="center" width="50%">
      <img src="screenshots/img2.png" alt="INTRUSHIELD detailed results view" width="100%"><br>
      <sub><b>2 · Detailed results</b> — per-flow classification output in tabular form.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="screenshots/img3.png" alt="INTRUSHIELD threat analysis view" width="100%"><br>
      <sub><b>3 · Threat analysis</b> — attack-category information and supporting details.</sub>
    </td>
    <td align="center" width="50%">
      <img src="screenshots/img4.png" alt="INTRUSHIELD export and reset actions" width="100%"><br>
      <sub><b>4 · Export &amp; reset</b> — download predictions or start a fresh analysis.</sub>
    </td>
  </tr>
</table>

---

## 🔍 Project Overview

### The problem
Modern networks generate enormous volumes of traffic, and malicious activity hides inside it. Security analysts need automated help to separate normal traffic from attacks — and, just as importantly, to understand *what kind* of attack they are looking at.

### Binary detection vs. attack-category classification

| Approach | Question answered | Limitation |
|---|---|---|
| **Binary detection** | *Is this flow malicious or benign?* | Gives no indication of the attack type, so triage and response are generic. |
| **Multiclass classification** *(INTRUSHIELD)* | *Is it benign — or is it a DDoS, PortScan, SSH-Patator, Web Attack…?* | Harder: classes are heavily imbalanced and some attacks look alike. |

Knowing the **category** of an attack lets analysts prioritise and respond appropriately — a port scan, a brute-force login attempt and a volumetric DoS call for very different reactions.

### What INTRUSHIELD does
INTRUSHIELD V3 is an end-to-end ML engineering project: dataset auditing, preprocessing, feature analysis, model experimentation, model packaging, and a deployed web application that classifies uploaded network flows into **12 traffic classes** using a **69-feature** schema.

---

## ✨ Key Features

| Feature | Description |
|---|---|
| 🧠 **Multiclass ML** | Supervised classification with `HistGradientBoostingClassifier`. |
| 📐 **69-feature schema** | A fixed input schema derived from the data audit and feature analysis. |
| 🎯 **12 supported classes** | BENIGN plus 11 attack categories. |
| 📤 **CSV upload** | Drag-and-drop style upload of network-flow files. |
| ✅ **Feature validation** | Uploaded files are checked against the expected feature schema. |
| 🧩 **Chunked inference** | Large CSV files are processed in chunks to keep memory use manageable. |
| 📊 **Prediction summaries** | Aggregate counts and totals for each analysis. |
| 🚨 **Threat distribution** | Breakdown of predicted classes across the uploaded flows. |
| 💾 **Downloadable predictions** | Export per-flow predictions as CSV. |
| 🌶️ **Flask backend** | Lightweight API serving the model, served with Gunicorn in production. |
| 🎨 **Custom frontend** | Hand-built HTML / CSS / JavaScript dashboard. |
| 📦 **Model packaging** | Final model and fitted imputer saved with Joblib, plus JSON metadata. |

---

## 🏗️ Technical Architecture

### Research-to-product pipeline

```mermaid
flowchart LR
    A[(CICIDS2017)] --> B[Dataset Audit]
    B --> C[Preprocessing]
    C --> D[Feature Analysis]
    D --> E[Model Experiments]
    E --> F[Final Model<br/>HistGradientBoosting]
    F --> G[Model Packaging<br/>joblib + metadata]
    G --> H[Flask Backend]
    H --> I[Web Dashboard]
    I --> J[CSV Inference Results]

    style A fill:#1f2937,stroke:#60a5fa,color:#fff
    style F fill:#14532d,stroke:#4ade80,color:#fff
    style I fill:#78350f,stroke:#fbbf24,color:#fff
    style J fill:#1f2937,stroke:#60a5fa,color:#fff
```

### Inference flow

```mermaid
sequenceDiagram
    actor U as User
    participant FE as Frontend (HTML/CSS/JS)
    participant BE as Flask Backend
    participant M as Model Artifact
    U->>FE: Upload network-flow CSV
    FE->>BE: POST file
    BE->>BE: Validate 69-feature schema
    loop Each chunk
        BE->>M: Impute + predict
        M-->>BE: Class labels
    end
    BE-->>FE: Summary + threat distribution
    FE-->>U: Dashboard + downloadable predictions
```

### Deployment architecture

```mermaid
flowchart LR
    G[GitHub Repository] -->|auto-deploy| R[Render Web Service]
    R --> S["Gunicorn<br/>1 worker · 300 s timeout"]
    S --> F[Flask app<br/>backend.app:app]
    F --> M[(models/<br/>intrushield_v3_final.joblib)]
    B[Browser] -->|HTTPS| R
```

The service is started on Render with:

```bash
gunicorn --bind 0.0.0.0:$PORT --workers 1 --timeout 300 backend.app:app
```

> The system performs **offline, file-based analysis**. There is no packet-capture component anywhere in the architecture.

---

## 🗂️ Dataset

**CICIDS2017** is a widely used intrusion-detection benchmark released by the Canadian Institute for Cybersecurity (University of New Brunswick). It contains benign traffic alongside common attacks, provided as labelled **network flows** extracted with CICFlowMeter. INTRUSHIELD uses it as the source for both training and held-out evaluation.

### Final supported classes (12)

| # | Class | # | Class |
|:-:|---|:-:|---|
| 1 | `BENIGN` | 7 | `DoS slowloris` |
| 2 | `Bot` | 8 | `FTP-Patator` |
| 3 | `DDoS` | 9 | `PortScan` |
| 4 | `DoS GoldenEye` | 10 | `SSH-Patator` |
| 5 | `DoS Hulk` | 11 | `Web Attack - Brute Force` |
| 6 | `DoS Slowhttptest` | 12 | `Web Attack - XSS` |

The final model consumes **69 input features** per flow.

> Detailed sample counts and per-class statistics are produced in the notebooks under [`notebooks/`](notebooks/) and visualised in [Research Visualisations](#-research-visualisations).

---

## 🧪 Data Audit & Preprocessing

CICIDS2017 is known to contain quality issues, so the project began with a structured audit rather than going straight to modelling. The notebooks cover:

| Stage | Purpose |
|---|---|
| **Dataset quality investigation** | Understand structure and consistency across the raw capture files. |
| **Label normalisation** | Harmonise class names so each attack maps to one consistent label. |
| **Missing-value analysis** | Quantify and locate missing entries. |
| **Infinite-value handling** | Detect and treat `inf` values arising from flow-rate computations. |
| **Duplicate investigation** | Examine duplicated records. |
| **Cross-file conflicting-label investigation** | Check whether identical flows carry different labels across files. |
| **Constant-feature analysis** | Identify features with no variance. |
| **Correlation & redundancy analysis** | Find highly correlated / redundant features. |
| **Feature selection / schema construction** | Define the final 69-feature input schema. |
| **Final preprocessing** | Apply a **fitted imputer**, saved with the model so inference reproduces training-time handling. |

---

## 🤖 Model Development

| Aspect | Detail |
|---|---|
| **Task** | Supervised multiclass classification (12 classes) |
| **Final algorithm** | `HistGradientBoostingClassifier` (scikit-learn) |
| **Preprocessing** | Saved, fitted imputer |
| **Model artifact** | [`models/intrushield_v3_final.joblib`](models/) |
| **Metadata** | [`models/model_metadata.json`](models/model_metadata.json) |

Candidate models were compared in the experimentation notebooks before the final model was selected; see [`notebooks/`](notebooks/) for the full methodology and results.

**Inference process:** the uploaded CSV is validated against the 69-feature schema → processed in chunks → missing values handled by the saved imputer → the trained model predicts one of the 12 classes per flow → results are aggregated into summaries and a downloadable export.

---

## 📈 Model Evaluation

### Held-out test evaluation

| Metric | Score |
|---|---:|
| Accuracy | 99.8686% |
| Balanced Accuracy | 91.8252% |
| Macro Precision | 89.2532% |
| Macro Recall | 91.8252% |
| Macro F1 | 90.3340% |
| Weighted F1 | 99.8715% |

### Five-fold stratified cross-validation (mean)

| Metric | Mean |
|---|---:|
| Accuracy | 99.838% |
| Balanced Accuracy | 91.083% |
| Macro Precision | 88.903% |
| Macro Recall | 91.083% |
| Macro F1 | 89.608% |
| Weighted F1 | 99.840% |

### Why not just look at accuracy?

CICIDS2017 is **heavily imbalanced**: benign and a few large attack classes dominate. A model can score very high accuracy while performing poorly on rare attacks. That is why this project emphasises:

- **Balanced Accuracy** — the average recall across classes, so every class counts equally.
- **Macro F1** — the unweighted mean of per-class F1, which exposes weakness on minority classes.

The gap between accuracy (~99.9%) and Macro F1 (~90%) shows that **minority classes remain the hard part** — notably **Bot**, **Web Attack - Brute Force** and **Web Attack - XSS**.

### What these numbers do — and don't — show

| Evaluation type | What it tells you |
|---|---|
| **Ordinary held-out test** | Performance on a held-out split of the same dataset. |
| **Stratified random 5-fold CV** | Stability across random, class-balanced splits of the same pooled data. |
| **Capture-aware generalisation** | Performance on *unseen capture scenarios*. **Not established by this project.** |

> [!WARNING]
> The five-fold cross-validation is **stratified random** cross-validation. It does **not** demonstrate generalisation to unseen network capture scenarios or other environments.

---

## 📊 Research Visualisations

### 1 · Attack distribution — counts
<p align="center"><img src="reports/figures/attack_distribution_counts.png" alt="Attack distribution counts" width="85%"></p>

Heatmap-style view of **absolute record counts** per attack class, illustrating the strong class imbalance the model has to handle.

### 2 · Attack distribution — percentages
<p align="center"><img src="reports/figures/attack_distribution_percentages.png" alt="Attack distribution percentages" width="85%"></p>

The same distribution expressed as **percentages**, making the relative dominance of large classes and rarity of minority classes easy to compare.

### 3 · Corrected feature correlation
<p align="center"><img src="reports/figures/corrected_feature_correlation.png" alt="Corrected feature correlation" width="85%"></p>

Feature-correlation matrix after the audit corrections, used to study **redundancy** between features during schema construction.

### 4 · Feature correlation heatmap
<p align="center"><img src="reports/figures/feature_correlation_heatmap.png" alt="Feature correlation heatmap" width="85%"></p>

Heatmap of pairwise feature correlations, highlighting blocks of strongly related flow features.

### 5 · Final confusion matrix
<p align="center"><img src="reports/figures/final_confusion_matrix.png" alt="Final confusion matrix" width="85%"></p>

Confusion matrix of the final model across the 12 classes. Strong diagonal mass indicates correct classification; off-diagonal cells show **which classes get confused**, which is where the minority-class limitations appear.

---

## 📁 Repository Structure

```text
INTRUSHIELD_V3/
├── backend/                 # Flask application (backend.app:app)
├── frontend/                # HTML / CSS / JavaScript dashboard
├── models/
│   ├── intrushield_v3_final.joblib   # Final model artifact
│   └── model_metadata.json           # Model metadata
├── data/
│   └── demo/
│       └── intrushield_demo_300k.csv.gz   # 300,000-record demo dataset
├── notebooks/               # Audit, preprocessing, feature analysis & experiments
├── reports/
│   └── figures/             # Research visualisations
├── screenshots/             # Application screenshots (img1–img4)
├── src/                     # Supporting source code
├── create_demo_dataset.py   # Script used to build the demo dataset
├── setup_project.py         # Project setup helper
├── requirements.txt         # Python dependencies
├── .python-version          # Python 3.11
├── .gitignore
└── README.md
```

| Directory | Purpose |
|---|---|
| `backend/` | API, schema validation, chunked inference. |
| `frontend/` | Dashboard UI. |
| `models/` | Packaged model and metadata required at runtime. |
| `data/demo/` | Demo CSV for trying the dashboard. |
| `notebooks/` | Reproducible research workflow. |
| `reports/` | Evaluation outputs and figures. |
| `screenshots/` | Images used in this README. |

---

## ⚙️ Installation & Local Execution

### 1. Clone

```bash
git clone https://github.com/rounakghosh345123/Intrushield.git
cd Intrushield
```

### 2. Create a Python 3.11 environment

**Linux / macOS**
```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell)**
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Start the Flask application

```powershell
python backend\app.py
```

Open `http://127.0.0.1:5000`. The app loads `models\intrushield_v3_final.joblib` at startup. The Flask development server is for local use, not production.

## Deploy to Render

The repository includes a Render Blueprint in `render.yaml`. The existing Render service is connected to `main`; after merging changes to that branch, use **Manual Deploy → Deploy latest commit** in the Render dashboard. For a new Blueprint deployment, connect the repository and review the service settings before creating the service. Render builds with the pinned Python dependencies, starts Gunicorn, and checks `/health`; a missing model causes the health check to fail.

The Blueprint uses Render's free web-service plan, which can sleep when idle. Its temporary filesystem is not durable, so generated prediction downloads may disappear after a restart. The service keeps the 250 MB upload limit and processes 5,000 rows per chunk by default; `INTRUSHIELD_CHUNK_SIZE` can be set to another positive value. Inference requests are serialized in the single application process to avoid simultaneous model working sets; requests wait synchronously rather than using a task queue. Larger chunks or model loading alongside other services may still exceed the free instance's memory.

**Public-service notice:** Render web services are reachable on the internet. This application does not implement user authentication or rate limiting. Do not upload sensitive traffic records or expose the service to untrusted users without adding appropriate access controls and operational safeguards.

---

## 🧰 Demo Dataset

**File:** `data/demo/intrushield_demo_300k.csv.gz` — a compressed CSV of **300,000** network-flow records.

### Purpose
A ready-to-use file for trying the dashboard without preparing your own data. It contains roughly **30% attack records**, so the threat-distribution views show a rich mix of classes rather than an almost entirely benign result.

### Extract

**Linux / macOS**
```bash
gunzip -k data/demo/intrushield_demo_300k.csv.gz
```

**Windows (PowerShell)**
```powershell
python -c "import gzip, shutil; src = r'data\demo\intrushield_demo_300k.csv.gz'; dst = r'data\demo\intrushield_demo_300k.csv'; shutil.copyfileobj(gzip.open(src, 'rb'), open(dst, 'wb'))"
```
(or use 7-Zip)

Choose the extracted `.csv` in **Analyze Traffic**. The browser checks the header against the live model schema before submission. The server validates it again.

### Test the dashboard
1. Open the [live app](https://intrushieldupdated.onrender.com/) or your local instance.
2. Upload `intrushield_demo_300k.csv`.
3. Review the prediction summary and threat distribution.
4. Download the predictions if desired.

> [!CAUTION]
> The demo file is a **demonstration dataset, not an independent evaluation set**. Predictions made on it are **not ground-truth evaluation results** and should not be quoted as model performance. The official metrics are in [Model Evaluation](#-model-evaluation).

---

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

---

## ⚠️ Limitations

- **CICIDS2017-specific** — training and evaluation use a single dataset.
- **CSV-based inference** — no live packet capture or real-time monitoring.
- **Unseen attacks** — detection of arbitrary attack types outside the 12 classes is not guaranteed.
- **Real-world variation** — performance may differ in environments unlike CICIDS2017.
- **Minority classes** — Bot, Web Attack - Brute Force and Web Attack - XSS remain challenging.
- **Uncalibrated probabilities** — model scores should not be read as calibrated confidence.
- **Cross-validation scope** — stratified random CV does not establish capture-aware generalisation.

---

## 🚀 Future Work

These are **planned directions, not existing features**:

- [ ] Capture-aware evaluation (e.g. splitting by capture day/scenario)
- [ ] External dataset validation
- [ ] Improved minority-class performance
- [ ] Explainable AI (feature attribution for predictions)
- [ ] Inference-speed optimisation
- [ ] Exploration of live network-flow integration
- [ ] Robustness and adversarial testing
- [ ] Probability calibration

---

## 📚 References

1. I. Sharafaldin, A. H. Lashkari, A. A. Ghorbani. *Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization.* ICISSP 2018. — Dataset: [CICIDS2017, Canadian Institute for Cybersecurity](https://www.unb.ca/cic/datasets/ids-2017.html)
2. G. Engelen, V. Rimmer, W. Joosen. *Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study.* IEEE Security and Privacy Workshops, 2021.
3. F. Pedregosa et al. *Scikit-learn: Machine Learning in Python.* JMLR 12, 2011.
4. J. H. Friedman. *Greedy Function Approximation: A Gradient Boosting Machine.* Annals of Statistics, 2001.

---

## 👤 Author

<div align="center">

**Rounak Ghosh**

B.Tech — Information Technology

*Independent Machine Learning and Cybersecurity Engineering Project*

[GitHub](https://github.com/rounakghosh345123)

</div>

---

<div align="center">

### Thanks for visiting

Explore the code, **[try the live application](https://intrushieldupdated.onrender.com/)**, open an issue with feedback or ideas, and contributions are welcome.

⭐ If you find this project useful, consider starring the repository.

</div>

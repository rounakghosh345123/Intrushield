import csv
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from backend import app as backend


class FixedModel:
    classes_ = np.array([0, 1])

    def __init__(self):
        self.seen_features = []

    def predict_proba(self, features):
        values = features.to_numpy() if hasattr(features, "to_numpy") else np.asarray(features)
        self.seen_features.append(values.copy())
        return np.tile([0.75, 0.25], (len(features), 1))


class FixedImputer:
    def __init__(self):
        self.seen_features = []

    def transform(self, features):
        values = features.to_numpy()
        self.seen_features.append(values.copy())
        return values


class PredictionApiTests(unittest.TestCase):
    def setUp(self):
        self.results_dir = tempfile.TemporaryDirectory()
        self.patches = [
            mock.patch.object(backend, "MODEL", FixedModel()),
            mock.patch.object(backend, "IMPUTER", None),
            mock.patch.object(backend, "FEATURES", ["feature_a", "feature_b"]),
            mock.patch.object(backend, "CLASSES", {"0": "BENIGN", "1": "DDoS"}),
            mock.patch.object(backend, "MODEL_NAME", "TestModel"),
            mock.patch.object(backend, "RESULTS_DIR", Path(self.results_dir.name)),
            mock.patch.object(backend, "CHUNK_SIZE", 2),
        ]
        for patcher in self.patches:
            patcher.start()
        self.client = backend.app.test_client()

    def tearDown(self):
        for patcher in reversed(self.patches):
            patcher.stop()
        self.results_dir.cleanup()

    def upload(self, contents, filename="flows.csv"):
        return self.client.post(
            "/predict",
            data={"file": (io.BytesIO(contents), filename)},
            content_type="multipart/form-data",
        )

    def test_bom_header_and_chunked_upload_return_full_download_contract(self):
        imputer = FixedImputer()
        with mock.patch.object(backend, "IMPUTER", imputer):
            response = self.upload(
                b"\xef\xbb\xbffeature_b,Label,feature_a\n2,BENIGN,1\n4,DDoS,3\n6,BENIGN,5\n"
            )
        payload = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(payload["success"])
        self.assertEqual(payload["rows_analyzed"], 3)
        self.assertEqual(payload["average_probability"], 0.75)
        self.assertNotIn("average_confidence", payload)
        self.assertEqual(len(payload["predictions"]), 3)
        self.assertEqual([len(batch) for batch in imputer.seen_features], [2, 1])
        self.assertEqual(imputer.seen_features[0][0].tolist(), [1.0, 2.0])
        self.assertEqual(backend.MODEL.seen_features[0][0].tolist(), [1.0, 2.0])

        download = self.client.get("/download/" + payload["result_id"])
        records = list(csv.DictReader(io.StringIO(download.get_data(as_text=True))))
        download.close()
        self.assertEqual(len(records), 3)
        self.assertIn("Predicted_Label", records[0])

    def test_missing_model_features_are_reported(self):
        response = self.upload(b"feature_a,Label\n1,BENIGN\n")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.get_json()["missing_features"],
            ["feature_b"],
        )

    def test_non_numeric_cells_are_counted_after_coercion(self):
        response = self.upload(b"feature_a,feature_b\nbad,2\n")
        payload = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(payload["invalid_cells_passed_as_nan"], 1)

    def test_download_rejects_malformed_result_ids(self):
        response = self.client.get("/download/not-a-valid-id")

        self.assertEqual(response.status_code, 404)

    def test_health_status_reflects_model_availability(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["model_loaded"])

        with mock.patch.object(backend, "MODEL", None):
            unavailable = self.client.get("/health")

        self.assertEqual(unavailable.status_code, 503)
        self.assertFalse(unavailable.get_json()["model_loaded"])

    def test_parser_error_removes_partial_result_file(self):
        response = self.upload(b"feature_a,feature_b\n1,2\n3,4\n5,6,7\n")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(list(Path(self.results_dir.name).iterdir()), [])

    def test_expired_result_cleanup_preserves_active_download(self):
        result_id = "a" * 32
        result_path = Path(self.results_dir.name) / (result_id + ".csv")
        result_path.write_text("row\n1\n", encoding="utf-8")
        expired_at = result_path.stat().st_mtime + 3600

        with mock.patch.object(backend, "RESULT_TTL_SECONDS", 60):
            with backend.RESULTS_LOCK:
                backend.ACTIVE_RESULTS.add(result_id)
            backend.cleanup_expired_results(now=expired_at)
            self.assertTrue(result_path.exists())

            with backend.RESULTS_LOCK:
                backend.ACTIVE_RESULTS.discard(result_id)
            backend.cleanup_expired_results(now=expired_at)

        self.assertFalse(result_path.exists())


if __name__ == "__main__":
    unittest.main()

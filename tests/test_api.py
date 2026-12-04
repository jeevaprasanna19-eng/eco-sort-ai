"""API tests. Run from the project root:  python -m pytest

They use a temporary database and upload folder. Tests that need a model build a tiny
throwaway network in a temporary folder; it only exercises the code path and is never
installed into models/.
"""
import io
import json
import os
import tempfile
from pathlib import Path

import pytest

TMP = Path(tempfile.mkdtemp(prefix="ecosort_test_"))
os.environ["ECOSORT_DATABASE_URL"] = f"sqlite:///{(TMP / 'test.db').as_posix()}"
os.environ["ECOSORT_UPLOAD_DIR"] = str(TMP / "uploads")
os.environ["ECOSORT_MODEL_PATH"] = str(TMP / "waste_classifier.keras")
os.environ["ECOSORT_CLASS_NAMES_PATH"] = str(TMP / "class_names.json")

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from backend.app import config  # noqa: E402
from backend.app.main import app  # noqa: E402

CLASSES = ["Plastic", "Paper", "Glass", "General Waste"]


def image_bytes(fmt="JPEG", colour=(20, 120, 200)):
    buffer = io.BytesIO()
    Image.new("RGB", (300, 200), colour).save(buffer, fmt)
    return buffer.getvalue()


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def upload(client, data, name="item.jpg"):
    return client.post("/api/predict", files={"file": (name, data, "image/jpeg")})


def test_missing_model_is_reported_not_faked(client):
    response = upload(client, image_bytes())
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "model_unavailable"
    assert client.get("/api/history").json()["data"]["total"] == 0
    assert client.get("/api/health").json()["data"]["status"] == "degraded"


@pytest.mark.parametrize("data,name,status", [
    (b"not an image", "fake.jpg", 400),
    (b"", "empty.jpg", 400),
    (image_bytes("GIF"), "renamed.png", 400),
    (image_bytes()[:200], "truncated.jpg", 400),
    (image_bytes(), "script.exe", 415),
    (b"0" * (config.MAX_UPLOAD_BYTES + 1), "big.jpg", 413),
])
def test_bad_uploads_rejected(client, data, name, status):
    response = upload(client, data, name)
    assert response.status_code == status
    assert response.json()["success"] is False


def test_pages_and_static_files(client):
    for path in ["/", "/upload.html", "/result.html", "/categories.html", "/history.html",
                 "/analytics.html", "/css/style.css", "/js/main.js", "/assets/chart.umd.min.js"]:
        assert client.get(path).status_code == 200, path
    assert client.get("/backend/app/main.py").status_code == 404
    assert client.get("/uploads/..%2Ftest.db").status_code == 404


def test_categories(client):
    assert len(client.get("/api/categories").json()["data"]) == 9


def test_full_workflow(client):
    import keras
    from keras import layers

    inputs = keras.Input((224, 224, 3))
    x = layers.GlobalAveragePooling2D()(layers.Rescaling(1 / 255)(inputs))
    keras.Model(inputs, layers.Dense(len(CLASSES), activation="softmax")(x)).save(config.MODEL_PATH)
    config.CLASS_NAMES_PATH.write_text(json.dumps(CLASSES))

    assert client.get("/api/health").json()["data"]["status"] == "healthy"
    response = upload(client, image_bytes("PNG"), "..\\..\\evil name.png")
    assert response.status_code == 201, response.text
    result = response.json()["data"]
    assert result["category"] in CLASSES
    assert result["image_filename"] == "evil name.png"
    top = result["top_predictions"]
    assert len(top) == 3 and top[0]["confidence"] >= top[1]["confidence"] >= top[2]["confidence"]
    assert str(TMP) not in response.text
    assert client.get(result["image_url"]).status_code == 200

    second = upload(client, image_bytes(colour=(200, 30, 30))).json()["data"]
    newest = client.get("/api/history?sort=newest").json()["data"]["items"]
    oldest = client.get("/api/history?sort=oldest").json()["data"]["items"]
    assert [r["id"] for r in newest] == [second["id"], result["id"]]
    assert [r["id"] for r in oldest] == [result["id"], second["id"]]
    filtered = client.get("/api/history", params={"category": result["category"]}).json()["data"]
    assert all(r["category"] == result["category"] for r in filtered["items"])
    assert client.get(f"/api/history/{result['id']}").json()["data"]["info"]["disposal"]

    summary = client.get("/api/analytics/summary").json()["data"]
    assert summary["total_predictions"] == 2
    assert summary["recyclable_count"] + summary["non_recyclable_count"] == 2
    distribution = client.get("/api/analytics/distribution").json()["data"]
    assert sum(c["count"] for c in distribution["categories"]) == 2
    daily = client.get("/api/analytics/daily?days=7&tz_offset=330").json()["data"]
    assert len(daily) == 7 and sum(d["count"] for d in daily) == 2

    assert client.delete(f"/api/history/{result['id']}").status_code == 200
    assert client.get(f"/api/history/{result['id']}").status_code == 404
    assert client.get(result["image_url"]).status_code == 404
    assert client.delete("/api/history/999999").status_code == 404
    assert client.get("/api/history/abc").status_code == 422

    config.CLASS_NAMES_PATH.write_text(json.dumps(CLASSES[:2]))
    os.utime(config.CLASS_NAMES_PATH, ns=(1, 1))
    assert upload(client, image_bytes()).status_code == 503

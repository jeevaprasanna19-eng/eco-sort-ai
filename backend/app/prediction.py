import json
import numpy as np
import tensorflow as tf

from pathlib import Path
from PIL import Image


ROOT_DIR = Path(__file__).resolve().parents[2]

MODEL_PATH = ROOT_DIR / "models" / "waste_model.keras"

CLASS_PATH = ROOT_DIR / "models" / "class_names.json"

model = tf.keras.models.load_model(MODEL_PATH)

with open(CLASS_PATH, "r") as file:
    class_names = json.load(file)


def predict_image(image: Image.Image):

    image = image.convert("RGB")

    image = image.resize((224, 224))

    image_array = np.array(
        image,
        dtype=np.float32
    )

    image_array = np.expand_dims(
        image_array,
        axis=0
    )

    predictions = model.predict(
        image_array,
        verbose=0
    )[0]

    predicted_index = int(np.argmax(predictions))

    predicted_class = class_names[predicted_index]

    confidence = float(predictions[predicted_index])

    display_names = {
        "trash": "General Waste",
        "cardboard": "Cardboard",
        "glass": "Glass",
        "metal": "Metal",
        "paper": "Paper",
        "plastic": "Plastic"
    }

    return {
        "predicted_class": predicted_class,
        "display_name": display_names.get(
            predicted_class,
            predicted_class
        ),
        "confidence": round(confidence * 100, 2)
    }

const API_URL = "http://127.0.0.1:8000/api/predict";

const imageInput = document.getElementById("imageInput");
const dropArea = document.getElementById("dropArea");
const preview = document.getElementById("preview");
const previewContainer = document.getElementById("previewContainer");
const uploadContent = document.getElementById("uploadContent");

const browseButton = document.getElementById("browseButton");
const removeButton = document.getElementById("removeImage");
const predictButton = document.getElementById("predictButton");
const buttonText = document.getElementById("buttonText");

const statusMessage = document.getElementById("status");
const result = document.getElementById("result");
const category = document.getElementById("category");
const confidence = document.getElementById("confidence");
const confidenceBar = document.getElementById("confidenceBar");
const fileName = document.getElementById("fileName");
const classifyAgain = document.getElementById("classifyAgain");

let selectedFile = null;

browseButton.addEventListener("click", (event) => {
    event.stopPropagation();
    imageInput.click();
});

dropArea.addEventListener("click", (event) => {
    if (
        event.target.closest("button") ||
        event.target.closest(".preview-container")
    ) return;

    imageInput.click();
});

imageInput.addEventListener("change", () => {
    if (imageInput.files.length > 0) {
        handleFile(imageInput.files[0]);
    }
});

function handleFile(file) {
    if (!file.type.startsWith("image/")) {
        statusMessage.textContent = "Please select a valid image.";
        return;
    }

    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
        statusMessage.textContent = "Please use JPG, PNG or WEBP.";
        return;
    }

    selectedFile = file;

    const reader = new FileReader();

    reader.onload = (event) => {
        preview.src = event.target.result;

        uploadContent.classList.add("hidden");
        previewContainer.classList.remove("hidden");

        fileName.textContent = file.name;

        predictButton.disabled = false;

        statusMessage.textContent = "Your image is ready for classification.";

        result.classList.add("hidden");
    };

    reader.readAsDataURL(file);
}

// Drag and drop

["dragenter", "dragover"].forEach((eventName) => {
    dropArea.addEventListener(eventName, (event) => {
        event.preventDefault();
        dropArea.classList.add("drag-over");
    });
});

["dragleave", "drop"].forEach((eventName) => {
    dropArea.addEventListener(eventName, (event) => {
        event.preventDefault();
        dropArea.classList.remove("drag-over");
    });
});

dropArea.addEventListener("drop", (event) => {
    const file = event.dataTransfer.files[0];

    if (file) {
        handleFile(file);
    }
});

// Remove selected image

removeButton.addEventListener("click", (event) => {
    event.stopPropagation();
    resetUpload();
});

function resetUpload() {
    selectedFile = null;
    imageInput.value = "";

    preview.src = "";
    previewContainer.classList.add("hidden");
    uploadContent.classList.remove("hidden");

    predictButton.disabled = true;

    result.classList.add("hidden");

    statusMessage.textContent = "Upload an image to begin classification.";
}

// Prediction

predictButton.addEventListener("click", async () => {
    if (!selectedFile) {
        statusMessage.textContent = "Please upload an image first.";
        return;
    }

    const formData = new FormData();
    formData.append("file", selectedFile);

    predictButton.disabled = true;
    buttonText.textContent = "⏳ Analyzing Image...";

    statusMessage.textContent = "AI is analyzing your waste image...";
    result.classList.add("hidden");

    try {
        const response = await fetch(API_URL, {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Prediction failed.");
        }

        if (!data.success || !data.prediction) {
            throw new Error("Unexpected response from the server.");
        }

        const prediction = data.prediction;

        category.textContent = prediction.display_name;
        confidence.textContent =
            Number(prediction.confidence).toFixed(2) + "%";

        confidenceBar.style.width =
            Math.min(100, Math.max(0, Number(prediction.confidence))) + "%";

        result.classList.remove("hidden");

        statusMessage.textContent = "Classification completed successfully!";

        result.scrollIntoView({
            behavior: "smooth",
            block: "nearest"
        });

    } catch (error) {
        console.error("Prediction error:", error);

        statusMessage.textContent =
            "Unable to classify image: " + error.message;

    } finally {
        predictButton.disabled = !selectedFile;
        buttonText.textContent = "✨ Classify My Waste";
    }
});

// Classify another image

classifyAgain.addEventListener("click", () => {
    resetUpload();

    document.getElementById("classifier").scrollIntoView({
        behavior: "smooth"
    });
});

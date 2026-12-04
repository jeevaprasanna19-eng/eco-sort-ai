# Training the model in Google Colab

1. Open <https://colab.research.google.com>, choose **File → Upload notebook**, and select `train_model.ipynb`.
2. **Runtime → Change runtime type → T4 GPU**.
3. In section 1 pick `DATA_SOURCE = "kaggle"` or `"drive"`.
   - Kaggle: if asked to sign in, create an API token (kaggle.com → Settings) and add `KAGGLE_USERNAME` and `KAGGLE_KEY` as Colab secrets.
   - Drive: upload dataset `.zip` files and list them in `DRIVE_ZIPS`. Images must sit in folders named after their label.
4. Run the cells in order. **Stop at section 3** and read the folder table and label mapping.
5. Check the missing-category report (section 4b).
6. Section 15 downloads `eco_sort_model.zip` and `eco_sort_test_set.zip`.

## Datasets

| Dataset (Kaggle) | Used for |
|---|---|
| `sumn2u/garbage-classification-v2` | metal, glass, biological, paper, battery, trash, cardboard, shoes, clothes, plastic |
| `akshat103/e-waste-image-dataset` | electronic items, to widen E-Waste beyond batteries |

| Dataset label | Target category |
|---|---|
| plastic / paper / cardboard / glass / metal | same name |
| biological | Organic Waste |
| battery, and the electronic item folders | E-Waste |
| clothes, shoes | Textile |
| trash | General Waste |

The first dataset's class list was checked against its published paper (<https://arxiv.org/html/2602.10500v1>).
The folder layouts of both Kaggle downloads, and the e-waste folder names, have **not** been verified
by downloading them. That is why section 3 prints them: add any unmapped folder to `ALIASES`.
Check each dataset's licence before using it.

## Installing the model on Windows (PowerShell, from the project root)

```powershell
Expand-Archive -Path "$HOME\Downloads\eco_sort_model.zip" -DestinationPath .\models -Force
Get-Content .\models\model_info.json
pip install tensorflow==<tensorflow value> keras==<keras value>
```

Required: `models\waste_classifier.keras` and `models\class_names.json`. Never edit the order in `class_names.json`.

## Evaluating locally

```powershell
Expand-Archive -Path "$HOME\Downloads\eco_sort_test_set.zip" -DestinationPath .\training\test_set -Force
python training\evaluate_model.py --data training\test_set
```

## Reading the results

- Look at per-class recall and the confusion matrix, not only accuracy.
- Combining two datasets can let the model learn a dataset's photo style instead of the material,
  which makes E-Waste test scores look better than real-world performance. Test with your own phone photos.
- Expect lower accuracy on cluttered scenes or several items in one photo.

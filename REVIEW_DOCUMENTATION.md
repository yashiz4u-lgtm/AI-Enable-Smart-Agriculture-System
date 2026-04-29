# AI Smart Agriculture Platform - Project Documentation

This documentation provides a comprehensive overview of the AI Smart Agriculture Platform, detailing its architecture, components, features, and setup instructions. It is designed to help you prepare for your technical review.

## 1. Project Overview

The AI Smart Agriculture Platform is a full-stack web application built to help farmers and agricultural professionals make data-driven decisions. By analyzing soil metrics (Nitrogen, Phosphorus, Potassium, pH) and environmental factors (temperature, humidity, rainfall), the application recommends the most suitable crops to plant and calculates personalized fertilizer adjustments.

It features a machine learning classification engine and an integrated AI chatbot (AgriBot) powered by Google Gemini, capable of answering context-aware agricultural questions based on the user's latest soil tests.

## 2. Tech Stack

- **Backend:** Python, Flask (Web Framework)
- **Frontend:** HTML, CSS, JavaScript (Jinja2 Templates)
- **Database:** SQLite (managed via Flask-SQLAlchemy)
- **Authentication:** Flask-Login, Werkzeug Security (scrypt hashing)
- **Machine Learning:** Scikit-Learn, XGBoost, Pandas, Numpy
- **Generative AI:** Google Generative AI (Gemini Flash-Lite API)

## 3. Directory Structure

```text
AI_Agriculture_Platform/
├── .env                       # Environment variables (GEMINI_API_KEY)
├── app.py                     # Main Flask application and routing logic
├── database.py                # SQLAlchemy Database Models (User, History)
├── train_model.py             # Script to train and save the XGBoost model
├── crop_recommendation.csv    # Source experimental dataset for ML training
├── crop_xgboost_model.pkl     # Trained XGBoost model (binary)
├── label_encoder.pkl          # Scikit-learn Label Encoder for crops (binary)
├── model_metadata.json        # Metadata about the model (Accuracy, Sample Count)
├── requirements.txt           # Python dependencies
├── static/                    # Frontend assets (CSS, JS, Images)
└── templates/                 # Jinja2 HTML templates
    ├── base.html
    ├── login.html
    ├── register.html
    ├── dashboard.html
    ├── predict.html
    ├── batch_predict.html
    └── history.html
```

## 4. Workflows and Features

### 4.1. Core Application Logic (`app.py`)
`app.py` is the main entry point for the application. Upon startup, it configures Flask, sets up SQLite, registers the LoginManager, and loads the pre-trained Machine Learning artifacts (`crop_xgboost_model.pkl` and `label_encoder.pkl`).

### 4.2. Crop Prediction & Fertilizer Recommendation
- **Crop Prediction:** Takes 7 variables (N, P, K, Temperature, Humidity, pH, Rainfall). It uses the `predict_proba` method of the XGBoost classifier to return the top 3 most likely crops alongside prediction confidence levels.
- **Fertilizer Recommendation:** Cross-references the top predicted crop against a hardcoded lookup table mapping crops to their Ideal NPK values (`CROP_IDEAL_NPK`). It calculates the deficit/excess and recommends required fertilizer (e.g., Urea for Nitrogen, DAP for Phosphorus, MOP for Potassium).

### 4.3. Machine Learning (`train_model.py`)
An independent script utilized to train the machine learning pipeline.
- Loads `crop_recommendation.csv`.
- Splits data (80% train, 20% test).
- Trains an `xgboost.XGBClassifier` with `mlogloss` evaluation.
- Outputs `crop_xgboost_model.pkl`, `label_encoder.pkl`, and `model_metadata.json` ensuring reproducibility.

### 4.4. The Database Schema (`database.py`)
Built using SQLAlchemy, the SQLite database contains two normalized tables.

1. **User Table:**
    - `id` (Integer, Primary Key)
    - `username` (String(150), Unique)
    - `password` (String(150)) - Stored as scrypt hash.

2. **History Table:**
    - `id` (Integer, Primary Key)
    - `user_id` (Integer, Foreign Key to User)
    - Inputs: `n`, `p`, `k`, `temperature`, `humidity`, `ph`, `rainfall` (Floats)
    - Output: `predicted_crop` (String)
    - `confidence` (Float)
    - `timestamp` (DateTime)

## 5. API and Routing Structure

| Route | Methods | Description |
|---|---|---|
| `/` | `GET` | Redirects to `/dashboard` if authenticated, else `/login`. |
| `/login` | `GET`, `POST` | Renders login page and authenticates users. |
| `/register` | `GET`, `POST` | Renders registration page and creates new user records. |
| `/logout` | `GET` | Ends the user session. |
| `/dashboard` | `GET` | Main landing page displaying the recent 5 prediction history items and a radar chart of ideal NPK values. |
| `/predict` | `GET`, `POST` | Validates manual form submissions (JSON via fetch API), logs the prediction to the database, and returns the top 3 predictions and fertilizer guidance. |
| `/batch_predict` | `GET`, `POST` | Accepts a `.csv` file with batch sensor readings. Returns a downloadable `.csv` file with predicted crops and appended fertilizer suggestions. |
| `/history` | `GET` | Displays comprehensive past prediction records for the current user. |
| `/chat` | `POST` | Processes queries for "AgriBot". It queries the database for the user's *most recent* soil record, injects it into a strict system prompt, and forwards to the Gemini Flash-Lite API to generate a context-aware answer. |

## 6. Setup and Installation

If you need to display or deploy the application:
1. Ensure Python 3.8+ is installed.
2. Navigate into the application directory.
3. Install Dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Set Up Environment Variables:
   Create a `.env` file containing your generative AI key:
   ```env
   GEMINI_API_KEY="your-gemini-api-key-here"
   ```
5. (Optional) Re-train the model if needed:
   ```bash
   python train_model.py
   ```
6. Start the server (runs by default on port 5001):
   ```bash
   python app.py
   ```

## 7. Key Talking Points for the Review
- **Scalability of the Prediction Engine:** The model operates directly in-memory (`model` and `encoder` are loaded during Flask's boot phase), enabling extremely fast predictions for user requests.
- **Data Privacy & AI Context:** To prevent the AI from generating erroneous answers, the `gemini-flash-lite-latest` bot is given localized user context based off the immediate recent row in the `History` database table. The prompt restricts it to focus specifically on the user's soil snapshot limitations.
- **Security:** Standard defense-in-depth methodologies apply. Passwords are securely hashed with Werkzeug's Scrypt, login sessions tightly manage endpoints using `Flask-Login` via `@login_required` decorators. All route models map correctly using Object-Relational Mapping (ORM) to protect against SQL injections.

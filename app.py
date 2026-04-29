import os
import pickle
import numpy as np
import pandas as pd
from io import StringIO
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, Response
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from database import db, User, History
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'smart_agriculture_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

with app.app_context():
    db.create_all()

model_path = os.path.join(os.path.dirname(__file__), 'crop_xgboost_model.pkl')
encoder_path = os.path.join(os.path.dirname(__file__), 'label_encoder.pkl')

try:
    with open(model_path, 'rb') as f:
        model = pickle.load(f)
    with open(encoder_path, 'rb') as f:
        encoder = pickle.load(f)
except FileNotFoundError:
    print("WARNING: Model files not found. Please run train_model.py first.")
    model, encoder = None, None

try:
    import json
    with open(os.path.join(os.path.dirname(__file__), 'model_metadata.json'), 'r') as f:
        model_metadata = json.load(f)
except FileNotFoundError:
    model_metadata = {'accuracy': 'N/A', 'num_samples': 'Unknown'}

CROP_IDEAL_NPK = {
    'rice': {'n': 90, 'p': 50, 'k': 40},
    'maize': {'n': 100, 'p': 60, 'k': 40},
    'chickpea': {'n': 40, 'p': 60, 'k': 80},
    'kidneybeans': {'n': 20, 'p': 60, 'k': 20},
    'pigeonpeas': {'n': 20, 'p': 60, 'k': 20},
    'mothbeans': {'n': 20, 'p': 40, 'k': 20},
    'mungbean': {'n': 20, 'p': 40, 'k': 20},
    'blackgram': {'n': 40, 'p': 60, 'k': 20},
    'lentil': {'n': 20, 'p': 60, 'k': 20},
    'pomegranate': {'n': 20, 'p': 10, 'k': 40},
    'banana': {'n': 100, 'p': 75, 'k': 50},
    'mango': {'n': 20, 'p': 20, 'k': 30},
    'grapes': {'n': 20, 'p': 120, 'k': 200},
    'watermelon': {'n': 100, 'p': 10, 'k': 50},
    'muskmelon': {'n': 100, 'p': 10, 'k': 50},
    'apple': {'n': 20, 'p': 125, 'k': 200},
    'orange': {'n': 20, 'p': 10, 'k': 10},
    'papaya': {'n': 50, 'p': 50, 'k': 50},
    'coconut': {'n': 20, 'p': 10, 'k': 30},
    'cotton': {'n': 120, 'p': 40, 'k': 20},
    'jute': {'n': 80, 'p': 40, 'k': 40},
    'coffee': {'n': 100, 'p': 20, 'k': 30}
}

def get_fertilizer_recommendation(crop, current_n, current_p, current_k):
    if crop not in CROP_IDEAL_NPK:
        return "Regular soil maintenance advised."
        
    ideal = CROP_IDEAL_NPK[crop]
    advice = []
    
    diff_n = ideal['n'] - current_n
    if diff_n > 0:
        advice.append(f"Nitrogen deficit: Add approx {int(diff_n)} kg/ha using Urea.")
    elif diff_n < -10:
        advice.append(f"Nitrogen excess: Reduce nitrogen-based fertilizers.")
        
    diff_p = ideal['p'] - current_p
    if diff_p > 0:
        advice.append(f"Phosphorus deficit: Add approx {int(diff_p)} kg/ha using DAP.")
        
    diff_k = ideal['k'] - current_k
    if diff_k > 0:
        advice.append(f"Potassium deficit: Add approx {int(diff_k)} kg/ha using MOP.")
        
    if not advice:
        return "Excellent! Soil nutrients perfectly match the optimal requirements for this crop."
        
    return " | ".join(advice)

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Login unsuccessful. Please check username and password.', 'error')
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists. Please choose a different one.', 'error')
            return redirect(url_for('register'))
            
        new_user = User(username=username, password=generate_password_hash(password, method='scrypt'))
        db.session.add(new_user)
        db.session.commit()
        
        flash('Account created successfully! Please log in.', 'success')
        return redirect(url_for('login'))
        
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    history = History.query.filter_by(user_id=current_user.id).order_by(History.timestamp.desc()).limit(5).all()
    # Find ideal NPK for radar chart
    ideal_npk = [0, 0, 0]
    if history and history[0].predicted_crop.lower() in CROP_IDEAL_NPK:
        crop_data = CROP_IDEAL_NPK[history[0].predicted_crop.lower()]
        ideal_npk = [crop_data['n'], crop_data['p'], crop_data['k']]
        
    return render_template('dashboard.html', history=history, ideal_npk=ideal_npk, model_metadata=model_metadata)

@app.route('/predict', methods=['GET', 'POST'])
@login_required
def predict():
    if request.method == 'POST':
        if not model or not encoder:
            return jsonify({'error': 'Machine Learning model not loaded.'}), 500
            
        try:
            data = request.get_json()
            n, p, k = float(data['n']), float(data['p']), float(data['k'])
            temp, hum = float(data['temperature']), float(data['humidity'])
            ph, rain = float(data['ph']), float(data['rainfall'])

            features = np.array([[n, p, k, temp, hum, ph, rain]])
            df_features = pd.DataFrame(features, columns=['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall'])
            
            probabilities = model.predict_proba(df_features)[0]
            top_3_indices = np.argsort(probabilities)[-3:][::-1]
            
            results = []
            for idx in top_3_indices:
                crop_name = encoder.inverse_transform([idx])[0]
                conf = float(probabilities[idx] * 100)
                results.append({'crop': crop_name.capitalize(), 'confidence': round(conf, 2)})
            
            primary_crop = results[0]['crop']
            primary_conf = float(results[0]['confidence'])
            recommendation = get_fertilizer_recommendation(primary_crop.lower(), n, p, k)
            
            record = History(
                user_id=current_user.id,
                n=n, p=p, k=k, temperature=temp, humidity=hum, ph=ph, rainfall=rain,
                predicted_crop=primary_crop.lower(), confidence=primary_conf
            )
            db.session.add(record)
            db.session.commit()
            
            return jsonify({
                'top_3': results,
                'recommendation': recommendation
            })
            
        except Exception as e:
            print(f"Prediction Error: {e}")
            return jsonify({'error': str(e)}), 400
            
    return render_template('predict.html')

@app.route('/batch_predict', methods=['GET', 'POST'])
@login_required
def batch_predict():
    if request.method == 'POST':
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'})
            
        file = request.files['file']
        if not file.filename.endswith('.csv'):
            return jsonify({'error': 'Must be a CSV file'})
            
        try:
            df = pd.read_csv(file)
            required_cols = ['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall']
            if not all(col in df.columns for col in required_cols):
                return jsonify({'error': 'CSV must contain exactly these columns: N,P,K,temperature,humidity,ph,rainfall'})
                
            X = df[required_cols]
            predictions = model.predict(X)
            predicted_crops = encoder.inverse_transform(predictions)
            
            df['Predicted Crop'] = [crop.capitalize() for crop in predicted_crops]
            
            # Optionally generate recommendations per row
            recommendations = []
            for i, row in df.iterrows():
                recommendations.append(get_fertilizer_recommendation(predicted_crops[i].lower(), row['N'], row['P'], row['K']))
            df['Fertilizer Recommendation'] = recommendations
            
            output = StringIO()
            df.to_csv(output, index=False)
            csv_data = output.getvalue()
            
            return jsonify({
                'table_data': df.to_dict(orient='records'),
                'csv_contents': csv_data
            })
            
        except Exception as e:
            return jsonify({'error': str(e)})

    return render_template('batch_predict.html')

@app.route('/history')
@login_required
def history():
    records = History.query.filter_by(user_id=current_user.id).order_by(History.timestamp.desc()).all()
    return render_template('history.html', records=records)

@app.route('/chat', methods=['POST'])
@login_required
def chat():
    if not GEMINI_API_KEY:
        return jsonify({'error': 'Google Gemini API key not found in server environment.'}), 500
        
    data = request.json
    if not data or 'message' not in data:
        return jsonify({'error': 'No message provided'}), 400
        
    user_msg = data['message']
    
    # Retrieve User Context
    recent = History.query.filter_by(user_id=current_user.id).order_by(History.timestamp.desc()).first()
    context_str = "The user has not predicted any crops yet. Answer their general agricultural questions."
    
    if recent:
        context_str = f"The user recently received a prediction for: {recent.predicted_crop.capitalize()} with {recent.confidence}% confidence. Their soil has N: {recent.n}, P: {recent.p}, K: {recent.k}, pH: {recent.ph}. Temp: {recent.temperature}°C, Humidity: {recent.humidity}%, Rainfall: {recent.rainfall}mm."
        
    system_prompt = f"""You are AgriBot, an expert agronomist AI assistant built into an online dashboard.
    Keep your answers highly concise, educational, and relatively brief (2-3 sentences max).
    If asked about the user's soil or crop, use this system context:
    [CONTEXT]
    {context_str}
    [/CONTEXT]
    Do not use generic pre-written text. Think independently as an agriculture expert.
    """
    
    try:
        model_llm = genai.GenerativeModel('gemini-flash-lite-latest')
        response = model_llm.generate_content(system_prompt + "\nUser Question: " + user_msg)
        return jsonify({'response': response.text})
    except Exception as e:
        print(f"Gemini API Error: {e}")
        if "429" in str(e) or "Quota" in str(e):
            return jsonify({'error': 'AI Rate Limit Exceeded (max 5 requests/min). Please wait 20 seconds and try again.'}), 429
        return jsonify({'error': 'Failed to reach AI. Please try again.'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)

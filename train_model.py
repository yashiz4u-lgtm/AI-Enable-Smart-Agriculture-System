import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
import xgboost as xgb
import pickle
import os
import json

def train_and_save():
    dataset_path = 'crop_recommendation.csv'
    print(f"Loading real dataset from {dataset_path}...")
    try:
        df = pd.read_csv(dataset_path)
    except FileNotFoundError:
        print("Dataset not found! Ensure the path is correct.")
        return
    
    X = df[['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall']]
    y = df['label']
    
    # Encode labels
    encoder = LabelEncoder()
    y_encoded = encoder.fit_transform(y)
    
    # Split
    X_train, X_test, y_train, y_test = train_test_split(X, y_encoded, test_size=0.2, random_state=42)
    
    print(f"Training XGBoost classifier on {len(X_train)} samples...")
    # Train
    model = xgb.XGBClassifier(
        n_estimators=100,
        learning_rate=0.1,
        max_depth=5,
        random_state=42,
        eval_metric='mlogloss'
    )
    model.fit(X_train, y_train)
    
    # Evaluate
    accuracy = model.score(X_test, y_test)
    print(f"Model trained successfully. Accuracy on test subset: {accuracy:.4f}")
    
    # Save model and encoder
    with open('crop_xgboost_model.pkl', 'wb') as f:
        pickle.dump(model, f)
        
    with open('label_encoder.pkl', 'wb') as f:
        pickle.dump(encoder, f)
        
    # Save metadata
    metadata = {
        'accuracy': round(float(accuracy) * 100, 2),
        'num_samples': len(X)
    }
    with open('model_metadata.json', 'w') as f:
        json.dump(metadata, f)
        
    print("Saved 'crop_xgboost_model.pkl', 'label_encoder.pkl', and 'model_metadata.json' to the current directory.")

if __name__ == '__main__':
    train_and_save()

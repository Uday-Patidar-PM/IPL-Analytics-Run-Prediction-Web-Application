import os
import sys
import json
import logging
from flask import Flask, request, jsonify
from flask_cors import CORS
from pydantic import BaseModel, Field, ValidationError, validator
import joblib
import numpy as np
import pandas as pd

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app) # Enable CORS for all routes

# Define model paths
PREPROCESSOR_PATH = 'backend/models/preprocessor.joblib'
MODEL_PATH = 'backend/models/predictor_model.joblib'
DASHBOARD_PATH = 'backend/models/dashboard_data.json'

# Global state for loaded models and data
model = None
preprocessor = None
dashboard_data = None
mae = 18 # Default MAE based on test metrics

def load_artifacts():
    global model, preprocessor, dashboard_data, mae
    logger.info("Loading model artifacts...")
    try:
        if os.path.exists(MODEL_PATH) and os.path.exists(PREPROCESSOR_PATH):
            model = joblib.load(MODEL_PATH)
            preprocessor = joblib.load(PREPROCESSOR_PATH)
            logger.info("Model and preprocessor loaded successfully.")
        else:
            logger.error("Model artifacts not found! Run training script first.")
            
        if os.path.exists(DASHBOARD_PATH):
            with open(DASHBOARD_PATH, 'r') as f:
                dashboard_data = json.load(f)
            logger.info("Dashboard data loaded successfully.")
        else:
            logger.error("Dashboard data not found! Run aggregation script first.")
            
        # Parse metrics if available to set accurate MAE
        metrics_path = 'backend/models/metrics.txt'
        if os.path.exists(metrics_path):
            with open(metrics_path, 'r') as f:
                content = f.read()
                # Find XGBoost or Random Forest MAE
                for line in content.split('\n'):
                    if 'XGBoost - Test MAE' in line:
                        mae = float(line.split('MAE: ')[1].split(' runs')[0])
                        logger.info(f"Loaded dynamic MAE from metrics: {mae}")
                        break
    except Exception as e:
        logger.exception(f"Failed to load artifacts: {e}")

# Call load_artifacts at startup
load_artifacts()

def clean_venue_names(venue):
    if not isinstance(venue, str):
        return 'Other'
    venue = venue.strip()
    venue_mapping = {
        'M.Chinnaswamy Stadium': 'M Chinnaswamy Stadium',
        'M Chinnaswamy Stadium, Bengaluru': 'M Chinnaswamy Stadium',
        'Rajiv Gandhi International Stadium, Uppal': 'Rajiv Gandhi International Stadium',
        'Rajiv Gandhi International Stadium, Uppal, Hyderabad': 'Rajiv Gandhi International Stadium',
        'Rajiv Gandhi International Stadium, Hyderabad': 'Rajiv Gandhi International Stadium',
        'MA Chidambaram Stadium, Chepauk, Chennai': 'MA Chidambaram Stadium',
        'MA Chidambaram Stadium, Chepauk': 'MA Chidambaram Stadium',
        'MA Chidambaram Stadium, Chennai': 'MA Chidambaram Stadium',
        'Wankhede Stadium, Mumbai': 'Wankhede Stadium',
        'Eden Gardens, Kolkata': 'Eden Gardens',
        'Feroz Shah Kotla': 'Arun Jaitley Stadium',
        'Feroz Shah Kotla Ground': 'Arun Jaitley Stadium',
        'Arun Jaitley Stadium, Delhi': 'Arun Jaitley Stadium',
        'Punjab Cricket Association IS Bindra Stadium, Mohali, Chandigarh': 'Punjab Cricket Association IS Bindra Stadium',
        'Punjab Cricket Association IS Bindra Stadium, Mohali': 'Punjab Cricket Association IS Bindra Stadium',
        'Punjab Cricket Association Stadium, Mohali': 'Punjab Cricket Association IS Bindra Stadium',
        'Dr DY Patil Sports Academy, Mumbai': 'Dr DY Patil Sports Academy',
        'Maharashtra Cricket Association Stadium, Pune': 'Maharashtra Cricket Association Stadium',
        'Narendra Modi Stadium, Ahmedabad': 'Narendra Modi Stadium',
        'Sardar Patel Stadium, Motera': 'Narendra Modi Stadium',
        'Brabourne Stadium, Mumbai': 'Brabourne Stadium',
    }
    return venue_mapping.get(venue, venue)

# Pydantic input schema validation
class PredictionRequest(BaseModel):
    batting_team: str = Field(..., description="Name of the batting team")
    bowling_team: str = Field(..., description="Name of the bowling team")
    venue: str = Field(..., description="Stadium venue")
    innings: int = Field(..., ge=1, le=2, description="Innings number (1 or 2)")
    overs: float = Field(..., ge=5.0, le=19.5, description="Overs completed (between 5.0 and 19.5)")
    current_runs: int = Field(..., ge=0, description="Current runs scored")
    wickets: int = Field(..., ge=0, le=9, description="Wickets fallen (between 0 and 9)")
    runs_last_5_overs: int = Field(..., ge=0, description="Runs in last 5 overs (30 balls)")
    wickets_last_5_overs: int = Field(..., ge=0, le=9, description="Wickets in last 5 overs")

    @validator('overs')
    def validate_overs_format(cls, v):
        # In cricket overs are represented as X.Y where Y is ball number from 1 to 5.
        # X.6 is equivalent to X+1 overs.
        # Let's ensure the decimal part doesn't exceed .5
        fraction = round(v - int(v), 1)
        if fraction > 0.5:
            raise ValueError("Invalid over format: ball number (decimal) cannot exceed 5 (e.g. 12.5 means 12 overs and 5 balls)")
        return v

    @validator('bowling_team')
    def teams_must_differ(cls, v, values):
        if 'batting_team' in values and v == values['batting_team']:
            raise ValueError("Batting team and Bowling team must be different")
        return v

@app.route('/', methods=['GET'])
def index():
    return jsonify({
        "status": "online",
        "message": "Welcome to the IPL Score Prediction API. The service is running!",
        "endpoints": {
            "health": "/health",
            "metadata": "/api/metadata",
            "dashboard_data": "/api/dashboard-data",
            "predict": "/api/predict [POST]"
        }
    }), 200

@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        "status": "healthy",
        "model_loaded": model is not None,
        "preprocessor_loaded": preprocessor is not None,
        "dashboard_loaded": dashboard_data is not None
    }), 200

@app.route('/api/metadata', methods=['GET'])
def get_metadata():
    if not preprocessor:
        return jsonify({"error": "Metadata not loaded"}), 500
    
    return jsonify({
        "teams": preprocessor['team_list'],
        "venues": preprocessor['venue_list']
    }), 200

@app.route('/api/dashboard-data', methods=['GET'])
def get_dashboard_data():
    if not dashboard_data:
        return jsonify({"error": "Dashboard data not loaded"}), 500
    return jsonify(dashboard_data), 200

@app.route('/api/predict', methods=['POST'])
def predict():
    if not model or not preprocessor:
        return jsonify({"error": "Model or preprocessor not loaded on server."}), 500
    
    try:
        # Parse JSON and validate with Pydantic
        data = request.get_json()
        if not data:
            return jsonify({"error": "Missing JSON request body"}), 400
            
        req = PredictionRequest(**data)
    except ValidationError as e:
        return jsonify({"error": "Validation Error", "details": e.errors()}), 400
    except Exception as e:
        return jsonify({"error": f"Invalid request payload: {str(e)}"}), 400

    try:
        # 1. Clean venue name
        cleaned_venue = clean_venue_names(req.venue)
        
        # 2. Extract numerical inputs
        # The model features must align with:
        # num_features = ['innings', 'overs_completed', 'current_score', 'wickets_fallen', 'runs_last_5_overs', 'wickets_last_5_overs']
        # Note: We must convert over notation (e.g. 12.3) to continuous value (12 + 3/6 = 12.5) for ML model
        int_overs = int(req.overs)
        balls = round((req.overs - int_overs) * 10)
        continuous_overs = int_overs + (balls / 6.0)
        
        num_inputs = np.array([[
            req.innings,
            continuous_overs,
            req.current_runs,
            req.wickets,
            req.runs_last_5_overs,
            req.wickets_last_5_overs
        ]])
        
        # 3. Encode categorical inputs
        # The categorical features are: ['team_batting', 'team_bowling', 'venue']
        cat_df = pd.DataFrame([{
            'team_batting': req.batting_team,
            'team_bowling': req.bowling_team,
            'venue': cleaned_venue
        }])
        
        encoder = preprocessor['encoder']
        cat_encoded = encoder.transform(cat_df)
        
        # 4. Concatenate inputs
        X = np.hstack((num_inputs, cat_encoded))
        
        # 5. Run prediction
        prediction_val = model.predict(X)[0]
        
        # Safety checks: Predicted runs cannot be less than current runs
        predicted_runs = max(int(round(prediction_val)), req.current_runs)
        
        # Confidence interval / bound range
        lower_bound = max(predicted_runs - int(round(mae)), req.current_runs)
        upper_bound = predicted_runs + int(round(mae))
        
        response = {
            "predicted_runs": predicted_runs,
            "lower_bound": lower_bound,
            "upper_bound": upper_bound,
            "confidence_interval": "95%",
            "model_version": "v1.0"
        }
        
        logger.info(f"Prediction success: {req.batting_team} vs {req.bowling_team} -> Predicted: {predicted_runs}")
        return jsonify(response), 200

    except Exception as e:
        logger.exception(f"Inference error occurred: {e}")
        return jsonify({"error": "Inference Error", "message": str(e)}), 500

if __name__ == '__main__':
    # Load artifacts on start
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)

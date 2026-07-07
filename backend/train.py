import os
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
import xgboost as xgb
from sklearn.metrics import mean_absolute_error, r2_score
import joblib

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

def prepare_data(ball_df_path, match_df_path):
    print("Loading data...")
    ball_df = pd.read_csv(ball_df_path)
    match_df = pd.read_csv(match_df_path)
    
    # Filter super overs
    ball_df = ball_df[ball_df['is_super_over'] == False]
    
    # Merge matches metadata to get venue
    print("Merging datasets...")
    match_venue_df = match_df[['match_id', 'venue']].drop_duplicates()
    df = ball_df.merge(match_venue_df, on='match_id', how='left')
    
    # Clean venue names
    df['venue'] = df['venue'].apply(clean_venue_names)
    
    # Sort values to ensure chronological sequence per match/innings
    df = df.sort_values(by=['match_id', 'innings', 'over_number', 'ball_number']).reset_index(drop=True)
    
    # Calculate cumulative metrics
    print("Calculating cumulative runs and wickets...")
    df['current_score'] = df.groupby(['match_id', 'innings'])['total_runs'].cumsum()
    
    # Check if is_wicket is boolean/integer and convert to int
    df['is_wicket'] = df['is_wicket'].astype(int)
    df['wickets_fallen'] = df.groupby(['match_id', 'innings'])['is_wicket'].cumsum()
    
    # Calculate legal balls to compute overs completed
    df['is_legal_ball'] = (~df['is_wide_ball'].fillna(False) & ~df['is_no_ball'].fillna(False)).astype(int)
    df['legal_balls_bowled'] = df.groupby(['match_id', 'innings'])['is_legal_ball'].cumsum()
    df['overs_completed'] = df['legal_balls_bowled'] / 6.0
    
    # Calculate rolling runs and wickets in last 5 overs (last 30 balls)
    print("Calculating rolling indicators for momentum...")
    df['runs_last_5_overs'] = (
        df.groupby(['match_id', 'innings'])['total_runs']
        .rolling(window=30, min_periods=1)
        .sum()
        .reset_index(level=[0, 1], drop=True)
    )
    df['wickets_last_5_overs'] = (
        df.groupby(['match_id', 'innings'])['is_wicket']
        .rolling(window=30, min_periods=1)
        .sum()
        .reset_index(level=[0, 1], drop=True)
    )
    
    # Calculate final score (target) for each innings
    print("Calculating final innings scores...")
    innings_totals = df.groupby(['match_id', 'innings'])['total_runs'].sum().reset_index().rename(columns={'total_runs': 'final_score'})
    df = df.merge(innings_totals, on=['match_id', 'innings'])
    
    # Filter dataset for training
    # We only train on balls after 5 overs (30 legal balls) to ensure rolling features are stable
    df_filtered = df[df['legal_balls_bowled'] >= 30].copy()
    
    # Ensure there are no nulls in columns of interest
    df_filtered = df_filtered.dropna(subset=['team_batting', 'team_bowling', 'venue', 'final_score'])
    
    return df_filtered

def train_and_evaluate(df):
    print("Splitting dataset into train (<=2022) and test (>=2023)...")
    
    # Categorical and numerical features
    cat_features = ['team_batting', 'team_bowling', 'venue']
    num_features = ['innings', 'overs_completed', 'current_score', 'wickets_fallen', 'runs_last_5_overs', 'wickets_last_5_overs']
    target = 'final_score'
    
    train_df = df[df['season_id'] <= 2022]
    test_df = df[df['season_id'] >= 2023]
    
    print(f"Train size: {len(train_df)} rows, Test size: {len(test_df)} rows")
    
    X_train_num = train_df[num_features].values
    X_test_num = test_df[num_features].values
    
    y_train = train_df[target].values
    y_test = test_df[target].values
    
    # One-Hot Encoding for categorical features
    encoder = OneHotEncoder(sparse_output=False, handle_unknown='ignore')
    X_train_cat = encoder.fit_transform(train_df[cat_features])
    X_test_cat = encoder.transform(test_df[cat_features])
    
    # Concatenate numerical and categorical features
    X_train = np.hstack((X_train_num, X_train_cat))
    X_test = np.hstack((X_test_num, X_test_cat))
    
    feature_names = num_features + list(encoder.get_feature_names_out(cat_features))
    
    print("Training models...")
    
    # 1. Baseline Linear Regression
    lr = LinearRegression()
    lr.fit(X_train, y_train)
    y_pred_lr = lr.predict(X_test)
    mae_lr = mean_absolute_error(y_test, y_pred_lr)
    r2_lr = r2_score(y_test, y_pred_lr)
    print(f"Linear Regression Baseline - Test MAE: {mae_lr:.2f} runs, R2: {r2_lr:.4f}")
    
    # 2. Random Forest Regressor
    print("Training Random Forest...")
    rf = RandomForestRegressor(n_estimators=100, max_depth=12, min_samples_split=5, random_state=42, n_jobs=-1)
    rf.fit(X_train, y_train)
    y_pred_rf = rf.predict(X_test)
    mae_rf = mean_absolute_error(y_test, y_pred_rf)
    r2_rf = r2_score(y_test, y_pred_rf)
    print(f"Random Forest - Test MAE: {mae_rf:.2f} runs, R2: {r2_rf:.4f}")
    
    # 3. XGBoost Regressor
    print("Training XGBoost...")
    xgb_model = xgb.XGBRegressor(n_estimators=150, max_depth=6, learning_rate=0.08, random_state=42, n_jobs=-1)
    xgb_model.fit(X_train, y_train)
    y_pred_xgb = xgb_model.predict(X_test)
    mae_xgb = mean_absolute_error(y_test, y_pred_xgb)
    r2_xgb = r2_score(y_test, y_pred_xgb)
    print(f"XGBoost - Test MAE: {mae_xgb:.2f} runs, R2: {r2_xgb:.4f}")
    
    # Save the best model
    best_model = xgb_model if mae_xgb < mae_rf else rf
    best_model_name = 'XGBoost' if mae_xgb < mae_rf else 'Random Forest'
    print(f"Selecting {best_model_name} as the production model.")
    
    # Create backend/models directory
    os.makedirs('backend/models', exist_ok=True)
    
    # Save model and preprocessors
    print("Saving model and preprocessor artifacts...")
    joblib.dump(best_model, 'backend/models/predictor_model.joblib')
    
    preprocessor = {
        'encoder': encoder,
        'cat_features': cat_features,
        'num_features': num_features,
        'feature_names': feature_names,
        'venue_list': sorted(df['venue'].unique().tolist()),
        'team_list': sorted(df['team_batting'].unique().tolist())
    }
    joblib.dump(preprocessor, 'backend/models/preprocessor.joblib')
    print("Model and preprocessor saved successfully!")
    
    # Save a file with metrics summary
    with open('backend/models/metrics.txt', 'w') as f:
        f.write(f"Best Model: {best_model_name}\n")
        f.write(f"Linear Regression Baseline - Test MAE: {mae_lr:.2f} runs, R2: {r2_lr:.4f}\n")
        f.write(f"Random Forest - Test MAE: {mae_rf:.2f} runs, R2: {r2_rf:.4f}\n")
        f.write(f"XGBoost - Test MAE: {mae_xgb:.2f} runs, R2: {r2_xgb:.4f}\n")

if __name__ == "__main__":
    df = prepare_data('ipl_ball_by_ball_2.csv', 'matches4.csv')
    train_and_evaluate(df)

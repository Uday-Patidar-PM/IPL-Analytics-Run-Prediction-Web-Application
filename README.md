# IPL Analytics & Run Prediction Web Application

An end-to-end, production-ready machine learning web application that predicts final innings scores in T20 cricket (specifically the IPL) in real-time. By utilizing gradient boosted trees (XGBoost) and rolling momentum feature engineering, this platform moves beyond simplistic run-rate projections to analyze the real-time context of the game.

---

## 🌟 Features

* **Live score predictor**: Inputs for batting/bowling teams, stadium venue, current overs, score, wickets, and rolling momentum (runs scored and wickets lost in the last 5 overs) to provide a mathematically-backed projection range.
* **Interactive dashboard**: Charts visualising historical insights:
  * **Venue Performance**: Average 1st vs 2nd innings scores per stadium.
  * **Seasonal Trends**: 1st innings scores averaged over seasons.
  * **Team Win Rates**: Success rate ranking of IPL franchises.
  * **Toss Decisions**: Outcomes of choosing to bat vs bowl first.
* **Decoupled REST API**: High-performance Flask backend utilizing **Pydantic** validation schemas.
* **Modern React Frontend**: Glowing, responsive glassmorphism dark-themed dashboard built with **Vite** and **Recharts**.
* **DevOps Ready**: Complete orchestration using **Docker** and **Docker Compose**.

---

## 🛠️ Tech Stack

* **Data & Machine Learning**: Python, Pandas, NumPy, Scikit-Learn, XGBoost, Joblib
* **Backend REST API**: Flask, Flask-CORS, Pydantic, Gunicorn
* **Frontend Web App**: React, Recharts, Lucide Icons, Vanilla CSS (Variables & Custom Tokens)
* **DevOps**: Docker, Docker Compose, Nginx

---

## 📈 Machine Learning Strategy

### Feature Engineering
Simple run-rate calculations (e.g., `current run rate * 20`) ignore cricket's dynamic nature. This project engineers features that capture match context:
* **Match Context**: Batting Team, Bowling Team, Venue, Innings (1st vs 2nd).
* **Current State**: Overs completed (legal balls count converted to continuous decimal), current runs, wickets fallen.
* **Momentum Indicators**: Runs scored in the last 5 overs (30 legal balls), wickets lost in the last 5 overs.

### Model Evaluation
The models were trained on seasons **2008–2022** and evaluated on a temporal test split of seasons **2023–2024**:
* **Multiple Linear Regression (Baseline)**: Test MAE of `17.18` runs ($R^2$: `0.5487`)
* **Random Forest Regressor**: Test MAE of `18.27` runs ($R^2$: `0.4527`)
* **XGBoost Regressor (Production Model)**: Test MAE of `17.97` runs ($R^2$: `0.4845`)

*Note: While Linear Regression scored a slightly lower absolute error on average, tree-based models like XGBoost are selected for production because they model boundary saturations (scoring limits) much better and prevent unrealistic run projections under extreme inputs.*

---

## 🚀 Getting Started

### Prerequisites
* Python 3.9+
* Node.js 18+
* (Optional) Docker & Docker Compose

### Local Development Setup

#### 1. Setup Backend API
1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the Flask server:
   ```bash
   python app.py
   ```
   *The API will run locally on **http://localhost:5000**.*

#### 2. Setup Frontend UI
1. Navigate to the frontend directory:
   ```bash
   cd ../frontend
   ```
2. Install NPM packages:
   ```bash
   npm install
   ```
3. Launch Vite development server:
   ```bash
   npm run dev
   ```
   *The application will launch on **http://localhost:5173** (or **5174**).*

---

## 🐳 Docker Deployment (Production)

You can launch the entire multi-container service stack with a single command using Docker Compose:

1. Build and start containers from the root directory:
   ```bash
   docker-compose up --build
   ```
2. Open the application:
   * Frontend (Nginx): **http://localhost**
   * Backend REST API (Gunicorn): **http://localhost:5000**

---

## 📂 Repository Structure

```
├── backend/
│   ├── app.py                 # Flask App entry point
│   ├── train.py               # Preprocessing, training, and serialization pipeline
│   ├── aggregate_data.py      # Pre-aggregates dashboard metrics
│   ├── requirements.txt       # Backend dependencies
│   ├── Dockerfile             # Multi-stage python image build
│   └── models/                # Saved models, encoders, and preprocessor JSON
├── frontend/
│   ├── src/
│   │   ├── App.jsx            # Main React component
│   │   ├── index.css          # Theme styles (custom styling system)
│   │   └── main.jsx
│   ├── index.html             # Entry html (configured with SEO titles/meta)
│   ├── Dockerfile             # Multi-stage node build serving via Nginx
│   └── package.json
├── matches4.csv               # Match-level historical dataset
├── ipl_ball_by_ball_2.csv     # Ball-by-ball match dataset
├── docker-compose.yml         # Container orchestrator config
└── README.md
```

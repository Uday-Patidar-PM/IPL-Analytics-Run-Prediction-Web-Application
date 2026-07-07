import React, { useState, useEffect } from 'react';
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
  LineChart, Line, PieChart, Cell, Pie, AreaChart, Area
} from 'recharts';
import { 
  TrendingUp, BarChart2, ShieldAlert, CheckCircle2, Play, Users, 
  HelpCircle, ChevronRight, Award, Compass
} from 'lucide-react';

const API_BASE_URL = 'http://localhost:5000';

const FALLBACK_TEAMS = [
  'Chennai Super Kings', 'Delhi Capitals', 'Gujarat Lions', 'Gujarat Titans',
  'Kochi Tuskers Kerala', 'Kolkata Knight Riders', 'Lucknow Super Giants',
  'Mumbai Indians', 'Pune Warriors', 'Punjab Kings', 'Rajasthan Royals',
  'Rising Pune Supergiant', 'Royal Challengers Bangalore', 'Sunrisers Hyderabad'
];

const FALLBACK_VENUES = [
  'Arun Jaitley Stadium', 'Brabourne Stadium', 'Dr DY Patil Sports Academy',
  'Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium', 'Dubai International Cricket Stadium',
  'Eden Gardens', 'Holkar Stadium', 'M Chinnaswamy Stadium', 'MA Chidambaram Stadium',
  'Maharashtra Cricket Association Stadium', 'Narendra Modi Stadium',
  'Punjab Cricket Association IS Bindra Stadium', 'Rajiv Gandhi International Stadium',
  'Saurashtra Cricket Association Stadium', 'Sawai Mansingh Stadium',
  'Sharjah Cricket Stadium', 'Sheikh Zayed Stadium', 'Wankhede Stadium'
];

export default function App() {
  const [activeTab, setActiveTab] = useState('predictor');
  const [teams, setTeams] = useState(FALLBACK_TEAMS);
  const [venues, setVenues] = useState(FALLBACK_VENUES);
  
  // Predictor inputs
  const [battingTeam, setBattingTeam] = useState('Royal Challengers Bangalore');
  const [bowlingTeam, setBowlingTeam] = useState('Kolkata Knight Riders');
  const [venue, setVenue] = useState('M Chinnaswamy Stadium');
  const [innings, setInnings] = useState(1);
  const [ballsBowled, setBallsBowled] = useState(60); // 10.0 overs completed (60 balls)
  const [currentRuns, setCurrentRuns] = useState(85);
  const [wickets, setWickets] = useState(2);
  const [runsLast5, setRunsLast5] = useState(40);
  const [wicketsLast5, setWicketsLast5] = useState(1);

  // Prediction Response
  const [prediction, setPrediction] = useState(null);
  const [predictLoading, setPredictLoading] = useState(false);
  const [predictError, setPredictError] = useState(null);

  // Dashboard Data
  const [dashboardData, setDashboardData] = useState(null);
  const [dashboardLoading, setDashboardLoading] = useState(true);

  // Load Metadata & Dashboard Data on mount
  useEffect(() => {
    // 1. Fetch Metadata (Teams & Venues)
    fetch(`${API_BASE_URL}/api/metadata`)
      .then(res => {
        if (!res.ok) throw new Error("Metadata API error");
        return res.json();
      })
      .then(data => {
        if (data.teams) setTeams(data.teams);
        if (data.venues) setVenues(data.venues);
      })
      .catch(err => console.warn("Using fallback teams and venues: API server not online."));

    // 2. Fetch Dashboard Data
    fetch(`${API_BASE_URL}/api/dashboard-data`)
      .then(res => {
        if (!res.ok) throw new Error("Dashboard API error");
        return res.json();
      })
      .then(data => {
        setDashboardData(data);
        setDashboardLoading(false);
      })
      .catch(err => {
        console.error("Error loading dashboard:", err);
        setDashboardLoading(false);
      });
  }, []);

  // Sync teams if selectors conflict
  useEffect(() => {
    if (battingTeam === bowlingTeam) {
      const remaining = teams.filter(t => t !== battingTeam);
      if (remaining.length > 0) {
        setBowlingTeam(remaining[0]);
      }
    }
  }, [battingTeam, teams]);

  // Convert balls back to cricket overs notation (X.Y)
  const oversInt = Math.floor(ballsBowled / 6);
  const ballsInt = ballsBowled % 6;
  const oversString = `${oversInt}.${ballsInt}`;

  // Handle Predict Trigger
  const handlePredict = async (e) => {
    e.preventDefault();
    setPredictLoading(true);
    setPredictError(null);

    // Format over string (e.g. 10.3)
    const floatOvers = parseFloat(oversString);

    const payload = {
      batting_team: battingTeam,
      bowling_team: bowlingTeam,
      venue: venue,
      innings: parseInt(innings),
      overs: floatOvers,
      current_runs: parseInt(currentRuns),
      wickets: parseInt(wickets),
      runs_last_5_overs: parseInt(runsLast5),
      wickets_last_5_overs: parseInt(wicketsLast5)
    };

    try {
      const res = await fetch(`${API_BASE_URL}/api/predict`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.error || "Prediction request failed");
      }
      setPrediction(data);
    } catch (err) {
      setPredictError(err.message || "Failed to make prediction. Make sure Flask API is running.");
    } finally {
      setPredictLoading(false);
    }
  };

  // Pie chart colors
  const COLORS = ['#06b6d4', '#a855f7', '#f43f5e', '#10b981'];

  return (
    <div className="dashboard-container">
      {/* Platform Header */}
      <header className="header">
        <div>
          <h1 className="gradient-text-cyan-purple">IPL Score Predictor & Analytics</h1>
          <p className="text-secondary" style={{ marginTop: '0.25rem' }}>Production-ready Match Context Forecasting Engine</p>
        </div>
        <div className="header-meta">
          Live Model: <span className="text-cyan" style={{ fontWeight: 700 }}>XGBoost v1.0</span>
        </div>
      </header>

      {/* Tabs Menu */}
      <div className="tabs-container">
        <button 
          className={`tab-btn ${activeTab === 'predictor' ? 'active' : ''}`}
          onClick={() => setActiveTab('predictor')}
        >
          <TrendingUp size={18} />
          Live Predictor
        </button>
        <button 
          className={`tab-btn ${activeTab === 'dashboard' ? 'active' : ''}`}
          onClick={() => setActiveTab('dashboard')}
        >
          <BarChart2 size={18} />
          Historical Insights
        </button>
      </div>

      {/* Tab Contents */}
      {activeTab === 'predictor' ? (
        <div className="animate-fade-in grid-cols-12">
          {/* Predictor Form */}
          <div className="col-span-8 glass-panel" style={{ padding: '2rem', gridColumn: 'span 7' }}>
            <h2 style={{ fontSize: '1.4rem', fontWeight: 700, marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Compass className="text-cyan" size={22} />
              In-Play Match Situation
            </h2>
            
            <form onSubmit={handlePredict}>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                <div className="form-group">
                  <label className="form-label">Batting Team</label>
                  <select 
                    className="form-input" 
                    value={battingTeam} 
                    onChange={(e) => setBattingTeam(e.target.value)}
                  >
                    {teams.map(t => <option key={t} value={t}>{t}</option>)}
                  </select>
                </div>
                
                <div className="form-group">
                  <label className="form-label">Bowling Team</label>
                  <select 
                    className="form-input" 
                    value={bowlingTeam} 
                    onChange={(e) => setBowlingTeam(e.target.value)}
                  >
                    {teams.filter(t => t !== battingTeam).map(t => (
                      <option key={t} value={t}>{t}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="form-group">
                <label className="form-label">Stadium / Venue</label>
                <select 
                  className="form-input" 
                  value={venue} 
                  onChange={(e) => setVenue(e.target.value)}
                >
                  {venues.map(v => <option key={v} value={v}>{v}</option>)}
                </select>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginTop: '0.5rem' }}>
                <div className="form-group">
                  <label className="form-label">Innings</label>
                  <select 
                    className="form-input" 
                    value={innings} 
                    onChange={(e) => setInnings(parseInt(e.target.value))}
                  >
                    <option value={1}>1st Innings</option>
                    <option value={2}>2nd Innings</option>
                  </select>
                </div>

                <div className="form-group">
                  <label className="form-label">Overs Completed</label>
                  <div className="range-slider-container" style={{ height: '2.5rem' }}>
                    <input 
                      type="range" 
                      min={30} 
                      max={119} 
                      step={1}
                      className="range-slider"
                      value={ballsBowled}
                      onChange={(e) => setBallsBowled(parseInt(e.target.value))}
                    />
                    <span className="badge-value">{oversString}</span>
                  </div>
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                <div className="form-group">
                  <label className="form-label">Current Score (Runs)</label>
                  <div className="range-slider-container" style={{ height: '2.5rem' }}>
                    <input 
                      type="range" 
                      min={0} 
                      max={280} 
                      className="range-slider"
                      value={currentRuns}
                      onChange={(e) => setCurrentRuns(parseInt(e.target.value))}
                    />
                    <span className="badge-value">{currentRuns}</span>
                  </div>
                </div>

                <div className="form-group">
                  <label className="form-label">Wickets Fallen</label>
                  <div className="range-slider-container" style={{ height: '2.5rem' }}>
                    <input 
                      type="range" 
                      min={0} 
                      max={9} 
                      className="range-slider"
                      value={wickets}
                      onChange={(e) => setWickets(parseInt(e.target.value))}
                    />
                    <span className="badge-value">{wickets}</span>
                  </div>
                </div>
              </div>

              <hr style={{ border: 'none', borderBottom: '1px solid var(--glass-border)', margin: '1.5rem 0' }} />
              
              <h3 style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '1rem', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                Momentum Indicators (Last 5 Overs)
              </h3>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                <div className="form-group">
                  <label className="form-label">Runs Scored</label>
                  <div className="range-slider-container" style={{ height: '2.5rem' }}>
                    <input 
                      type="range" 
                      min={0} 
                      max={120} 
                      className="range-slider"
                      value={runsLast5}
                      onChange={(e) => setRunsLast5(parseInt(e.target.value))}
                    />
                    <span className="badge-value">{runsLast5}</span>
                  </div>
                </div>

                <div className="form-group">
                  <label className="form-label">Wickets Lost</label>
                  <div className="range-slider-container" style={{ height: '2.5rem' }}>
                    <input 
                      type="range" 
                      min={0} 
                      max={wickets} 
                      className="range-slider"
                      value={wicketsLast5}
                      onChange={(e) => setWicketsLast5(parseInt(e.target.value))}
                    />
                    <span className="badge-value">{wicketsLast5}</span>
                  </div>
                </div>
              </div>

              <button 
                type="submit" 
                className="btn-primary gradient-bg-cyan-purple"
                disabled={predictLoading}
                style={{ marginTop: '1rem' }}
              >
                {predictLoading ? "Computing Trajectories..." : (
                  <>
                    <Play size={18} fill="#000" />
                    Calculate Prediction
                  </>
                )}
              </button>
            </form>
          </div>

          {/* Predictor Output Card */}
          <div className="col-span-4" style={{ gridColumn: 'span 5', display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
            <div className="glass-panel" style={{ padding: '2rem', flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'center', minHeight: '350px', position: 'relative', overflow: 'hidden' }}>
              <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: '4px' }} className="gradient-bg-cyan-purple" />
              
              {predictError && (
                <div style={{ textAlign: 'center', padding: '1rem', color: 'var(--accent-rose)' }}>
                  <ShieldAlert size={48} style={{ marginBottom: '1rem' }} />
                  <p style={{ fontWeight: 600 }}>Inference Failed</p>
                  <p style={{ fontSize: '0.85rem', marginTop: '0.5rem', color: 'var(--text-secondary)' }}>{predictError}</p>
                </div>
              )}

              {!predictError && !prediction && !predictLoading && (
                <div style={{ textAlign: 'center', padding: '1.5rem', color: 'var(--text-secondary)' }}>
                  <TrendingUp size={48} className="text-cyan" style={{ marginBottom: '1.5rem', opacity: 0.5 }} />
                  <h3 style={{ color: 'var(--text-primary)', fontWeight: 600 }}>Awaiting Inputs</h3>
                  <p style={{ fontSize: '0.9rem', marginTop: '0.5rem' }}>
                    Adjust the sliders to set the live match situation and click <strong>Calculate Prediction</strong>.
                  </p>
                </div>
              )}

              {predictLoading && (
                <div style={{ textAlign: 'center' }}>
                  <div style={{ width: '50px', height: '50px', border: '4px solid var(--bg-tertiary)', borderTopColor: 'var(--accent-cyan)', borderRadius: '50%', animation: 'spin 1s linear infinite', margin: '0 auto 1.5rem' }} />
                  <h3>Evaluating Match State</h3>
                  <p style={{ fontSize: '0.9rem', color: 'var(--text-secondary)', marginTop: '0.5rem' }}>Running XGBoost regression tree ensembles...</p>
                  
                  <style>{`
                    @keyframes spin {
                      0% { transform: rotate(0deg); }
                      100% { transform: rotate(360deg); }
                    }
                  `}</style>
                </div>
              )}

              {prediction && !predictLoading && !predictError && (
                <div className="animate-fade-in" style={{ textAlign: 'center' }}>
                  <CheckCircle2 size={36} className="text-emerald" style={{ marginBottom: '1rem' }} />
                  <p className="form-label" style={{ marginBottom: '0.25rem' }}>Predicted Final Score</p>
                  
                  <h2 style={{ fontSize: '4rem', fontWeight: 800, lineHeight: 1 }} className="gradient-text-cyan-purple">
                    {prediction.predicted_runs}
                  </h2>
                  
                  <p className="text-secondary" style={{ fontSize: '0.95rem', marginTop: '0.5rem' }}>
                    Innings Total Projection Range
                  </p>

                  <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '1rem', marginTop: '1.5rem' }}>
                    <div style={{ background: 'var(--bg-tertiary)', padding: '0.75rem 1.25rem', borderRadius: 'var(--radius-md)', border: '1px solid var(--glass-border)' }}>
                      <span style={{ fontSize: '0.75rem', display: 'block', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Min Total</span>
                      <span style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--text-primary)' }}>{prediction.lower_bound}</span>
                    </div>
                    <ChevronRight size={20} className="text-muted" />
                    <div style={{ background: 'var(--bg-tertiary)', padding: '0.75rem 1.25rem', borderRadius: 'var(--radius-md)', border: '1px solid var(--glass-border)' }}>
                      <span style={{ fontSize: '0.75rem', display: 'block', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Max Total</span>
                      <span style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--text-primary)' }}>{prediction.upper_bound}</span>
                    </div>
                  </div>

                  <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '2rem' }}>
                    *Projection incorporates stadium scoring history, batting/bowling profiles, current run-rate, and remaining wickets resource pool. Confidence limit: {prediction.confidence_interval}.
                  </p>
                </div>
              )}
            </div>

            <div className="glass-panel" style={{ padding: '1.5rem', fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
              <h4 style={{ color: 'var(--text-primary)', fontWeight: 600, marginBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                <Award size={16} className="text-purple" />
                Context Dynamics
              </h4>
              <p>
                Matches are highly variable. At {oversString} overs, having {wickets} wickets down is evaluated dynamically against {venue} historical thresholds. Teams scoring {runsLast5} in the last 5 overs establish a momentum factor of {(runsLast5 / 5).toFixed(1)} runs/over.
              </p>
            </div>
          </div>
        </div>
      ) : (
        /* Analytical Dashboards Tab */
        <div className="animate-fade-in">
          {dashboardLoading ? (
            <div className="glass-panel" style={{ padding: '4rem', textAlign: 'center' }}>
              <div style={{ width: '50px', height: '50px', border: '4px solid var(--bg-tertiary)', borderTopColor: 'var(--accent-purple)', borderRadius: '50%', animation: 'spin 1s linear infinite', margin: '0 auto 1.5rem' }} />
              <h3>Retrieving Database Insights...</h3>
            </div>
          ) : !dashboardData ? (
            <div className="glass-panel" style={{ padding: '4rem', textAlign: 'center', color: 'var(--accent-rose)' }}>
              <ShieldAlert size={48} style={{ margin: '0 auto 1rem' }} />
              <h3>Dashboard Unavailable</h3>
              <p style={{ fontSize: '0.9rem', color: 'var(--text-secondary)', marginTop: '0.5rem' }}>Failed to retrieve data. Make sure Flask API is online.</p>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
              {/* Row 1: Venue Averages and seasonal trends */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
                {/* Stadium Scores Chart */}
                <div className="glass-panel" style={{ padding: '1.5rem' }}>
                  <h3 style={{ fontSize: '1.1rem', fontWeight: 600, marginBottom: '1.5rem' }}>Average Innings Score by Stadium</h3>
                  <div style={{ width: '100%', height: '300px' }}>
                    <ResponsiveContainer>
                      <BarChart data={dashboardData.venues} margin={{ bottom: 30, right: 10 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                        <XAxis dataKey="venue" angle={-45} textAnchor="end" interval={0} stroke="var(--text-secondary)" fontSize={10} />
                        <YAxis domain={[100, 200]} stroke="var(--text-secondary)" />
                        <Tooltip contentStyle={{ background: 'var(--bg-secondary)', borderColor: 'var(--glass-border)' }} />
                        <Legend verticalAlign="top" height={36} />
                        <Bar name="1st Innings Avg" dataKey="avg_1st_innings" fill="#06b6d4" radius={[4, 4, 0, 0]} />
                        <Bar name="2nd Innings Avg" dataKey="avg_2nd_innings" fill="#a855f7" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                {/* Seasonal Trends */}
                <div className="glass-panel" style={{ padding: '1.5rem' }}>
                  <h3 style={{ fontSize: '1.1rem', fontWeight: 600, marginBottom: '1.5rem' }}>Historical 1st Innings Average Score by Year</h3>
                  <div style={{ width: '100%', height: '300px' }}>
                    <ResponsiveContainer>
                      <AreaChart data={dashboardData.seasons}>
                        <defs>
                          <linearGradient id="colorScore" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.4}/>
                            <stop offset="95%" stopColor="#06b6d4" stopOpacity={0}/>
                          </linearGradient>
                        </defs>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                        <XAxis dataKey="season" stroke="var(--text-secondary)" />
                        <YAxis domain={[140, 185]} stroke="var(--text-secondary)" />
                        <Tooltip contentStyle={{ background: 'var(--bg-secondary)', borderColor: 'var(--glass-border)' }} />
                        <Area type="monotone" name="1st Innings Runs" dataKey="avg_1st_innings" stroke="#06b6d4" strokeWidth={2} fillOpacity={1} fill="url(#colorScore)" />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>

              {/* Row 2: Team Win Percentages and Toss Impact */}
              <div style={{ display: 'grid', gridTemplateColumns: '1.4fr 1fr', gap: '1.5rem' }}>
                {/* Team stats */}
                <div className="glass-panel" style={{ padding: '1.5rem' }}>
                  <h3 style={{ fontSize: '1.1rem', fontWeight: 600, marginBottom: '1.5rem' }}>IPL Teams Win Rate (%)</h3>
                  <div style={{ width: '100%', height: '400px' }}>
                    <ResponsiveContainer>
                      <BarChart data={dashboardData.teams.slice(0, 10)} layout="vertical" margin={{ left: 30, right: 20 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                        <XAxis type="number" stroke="var(--text-secondary)" domain={[0, 65]} />
                        <YAxis type="category" dataKey="team" stroke="var(--text-secondary)" fontSize={10} width={120} />
                        <Tooltip contentStyle={{ background: 'var(--bg-secondary)', borderColor: 'var(--glass-border)' }} />
                        <Bar name="Win rate %" dataKey="win_rate" fill="#a855f7" radius={[0, 4, 4, 0]}>
                          {dashboardData.teams.slice(0, 10).map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={index === 0 ? '#06b6d4' : '#a855f7'} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                {/* Toss Impact */}
                <div className="glass-panel" style={{ padding: '1.5rem', display: 'flex', flexDirection: 'column' }}>
                  <h3 style={{ fontSize: '1.1rem', fontWeight: 600, marginBottom: '1.5rem' }}>Toss Decision Distribution</h3>
                  <div style={{ width: '100%', height: '240px', position: 'relative' }}>
                    <ResponsiveContainer>
                      <PieChart>
                        <Pie
                          data={dashboardData.toss}
                          cx="50%"
                          cy="50%"
                          innerRadius={60}
                          outerRadius={80}
                          paddingAngle={5}
                          dataKey="total"
                          nameKey="decision"
                          label
                        >
                          {dashboardData.toss.map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip contentStyle={{ background: 'var(--bg-secondary)', borderColor: 'var(--glass-border)' }} />
                        <Legend verticalAlign="bottom" height={36} />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                  
                  {/* Detailed rates details */}
                  <div style={{ marginTop: 'auto', display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                    {dashboardData.toss.map((t, idx) => (
                      <div key={t.decision} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0.6rem 0.8rem', background: 'var(--bg-tertiary)', borderRadius: 'var(--radius-sm)', borderLeft: `4px solid ${COLORS[idx % COLORS.length]}` }}>
                        <span style={{ fontWeight: 600 }}>Toss &gt; Choose {t.decision.toUpperCase()}</span>
                        <span className="text-secondary" style={{ fontSize: '0.85rem' }}>
                          Win matches: <strong style={{ color: 'var(--text-primary)' }}>{t.win_rate}%</strong>
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

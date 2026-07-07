import pandas as pd
import json
import os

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

def generate_dashboard_data():
    print("Generating dashboard metrics...")
    matches = pd.read_csv('matches4.csv')
    balls = pd.read_csv('ipl_ball_by_ball_2.csv')
    
    # 1. Clean data
    matches['venue'] = matches['venue'].apply(clean_venue_names)
    
    # 2. Venue analysis: average scores by innings
    # Calculate final scores per match and innings
    balls = balls[balls['is_super_over'] == False]
    innings_totals = balls.groupby(['match_id', 'innings'])['total_runs'].sum().reset_index()
    
    # Merge venue info into innings_totals
    match_venues = matches[['match_id', 'venue']].drop_duplicates()
    innings_scores = innings_totals.merge(match_venues, on='match_id', how='inner')
    
    # Filter for standard innings 1 and 2
    innings_scores = innings_scores[innings_scores['innings'].isin([1, 2])]
    
    # Group by venue and innings to get average scores
    venue_stats = innings_scores.groupby(['venue', 'innings'])['total_runs'].mean().unstack().reset_index()
    venue_stats.columns = ['venue', 'avg_1st_innings', 'avg_2nd_innings']
    venue_stats = venue_stats.fillna(0)
    
    # Keep top 15 venues by number of matches to avoid cluttering the charts
    top_venues = innings_scores['venue'].value_counts().index[:15]
    venue_data = venue_stats[venue_stats['venue'].isin(top_venues)].to_dict(orient='records')
    
    # 3. Seasonal Trends: Average 1st innings scores by season
    # Merge season into innings_totals
    match_seasons = matches[['match_id', 'season']].drop_duplicates()
    season_scores = innings_totals.merge(match_seasons, on='match_id', how='inner')
    season_1st_avg = season_scores[season_scores['innings'] == 1].groupby('season')['total_runs'].mean().reset_index()
    season_1st_avg.columns = ['season', 'avg_1st_innings']
    season_data = season_1st_avg.to_dict(orient='records')
    
    # 4. Team Win Percentages
    # Standardise match winner and teams (already matched, but remove invalid records)
    matches_valid = matches.dropna(subset=['team1', 'team2', 'match_winner'])
    
    # Calculate wins per team
    win_counts = matches_valid['match_winner'].value_counts()
    # Calculate total matches played per team
    team_matches = {}
    for team in matches_valid['team1'].unique():
        t_matches = matches_valid[(matches_valid['team1'] == team) | (matches_valid['team2'] == team)]
        team_matches[team] = len(t_matches)
        
    team_win_rate = []
    for team, total in team_matches.items():
        wins = win_counts.get(team, 0)
        win_rate = (wins / total) * 100 if total > 0 else 0
        team_win_rate.append({
            'team': team,
            'matches_played': total,
            'wins': int(wins),
            'win_rate': round(win_rate, 2)
        })
        
    team_win_rate = sorted(team_win_rate, key=lambda x: x['win_rate'], reverse=True)
    
    # 5. Toss Decision Win rates
    # How does toss decision affect win rate?
    toss_wins = matches_valid[matches_valid['toss_winner'] == matches_valid['match_winner']]
    toss_decision_stats = matches_valid['toss_decision'].value_counts().to_dict()
    toss_decision_wins = toss_wins['toss_decision'].value_counts().to_dict()
    
    toss_data = []
    for decision, total in toss_decision_stats.items():
        wins = toss_decision_wins.get(decision, 0)
        win_rate = (wins / total) * 100 if total > 0 else 0
        toss_data.append({
            'decision': decision,
            'total': total,
            'wins': wins,
            'win_rate': round(win_rate, 2)
        })
        
    # Combine all dashboard data
    dashboard_payload = {
        'venues': venue_data,
        'seasons': season_data,
        'teams': team_win_rate,
        'toss': toss_data
    }
    
    # Write to backend/models/dashboard_data.json
    os.makedirs('backend/models', exist_ok=True)
    with open('backend/models/dashboard_data.json', 'w') as f:
        json.dump(dashboard_payload, f, indent=4)
        
    print("Dashboard metrics saved successfully!")

if __name__ == '__main__':
    generate_dashboard_data()

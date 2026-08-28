import streamlit as st
import pandas as pd
import os

# --- PAGE CONFIG ---
st.set_page_config(page_title="College Football Pick'em", page_icon="🏈", layout="wide")

DATA_FILE = "College_Football_Pick-Em.csv"
PICKS_FILE = "Player_Picks.csv"

# --- LOAD DATA ---
@st.cache_data
def load_games():
    if os.path.exists(DATA_FILE):
        return pd.read_csv(DATA_FILE)
    else:
        # Fallback default dataframe if file is missing
        data = {
            'Week': [0, 0, 0, 0, 0, 0, 0],
            'Team 1': ['North Carolina', 'San Jose State', 'NC State', 'Jacksonville State', 'Hawaii', 'New Mexico State', 'Memphis'],
            'Team 2': ['TCU', 'USC', 'Virginia', 'North Dakota State', 'Stanford', 'Florida State', 'UNLV'],
            'Betting Line Winner': ['TCU -8.5', 'USC -38.5', 'UVA -4', 'NDSU -7', 'STAN -4', 'FSU -31.5', 'UNLV -4.5'],
            'Spread': [-8.5, -38.5, -4.0, -7.0, -4.0, -31.5, -4.5],
            'Actual Game Winner': [None, None, None, None, None, None, None]
        }
        return pd.DataFrame(data)

def load_picks():
    if os.path.exists(PICKS_FILE):
        return pd.read_csv(PICKS_FILE)
    else:
        return pd.DataFrame(columns=['Week', 'Player', 'Game_Index', 'Pick'])

df_games = load_games()
df_picks = load_picks()

# --- HELPER FUNCTIONS ---
def get_favorite_and_underdog(row):
    line_str = str(row['Betting Line Winner'])
    spread = abs(row['Spread'])
    # Determine favorite based on negative spread or text
    if row['Spread'] < 0:
        parts = line_str.rsplit(' ', 1)
        favorite = parts[0].strip()
        underdog = row['Team 1'] if favorite == row['Team 2'] else row['Team 2']
    else:
        favorite = row['Team 1']
        underdog = row['Team 2']
    return favorite, underdog, spread

def calculate_points(row, pick):
    actual_winner = row['Actual Game Winner']
    if pd.isna(actual_winner) or pd.isna(pick):
        return 0
    if pick != actual_winner:
        return 0 # Incorrect
    
    favorite, underdog, spread = get_favorite_and_underdog(row)
    
    if pick == favorite:
        return 2 # Favorite win
    elif pick == underdog:
        if spread <= 7:
            return 3 # Small underdog
        else:
            return 4 # Big underdog
    return 0

# --- MAIN APP LAYOUT ---
st.title("🏈 College Football Pick'em Pool")
st.markdown("Welcome! Make your picks for each week, track the live leaderboard, and see who can sniff out the best upsets.")

# Tabs for navigation
tab_picks, tab_leaderboard, tab_rules, tab_admin = st.tabs(["📝 Make Picks", "🏆 Leaderboard", "📖 Rules & Scoring", "⚙️ Admin / Add Games"])

# --- TAB 1: MAKE PICKS ---
with tab_picks:
    st.header("Submit Your Weekly Picks")
    
    col1, col2 = st.columns([1, 2])
    with col1:
        player_name = st.text_input("Your Name:", placeholder="e.g., Jacob")
        selected_week = st.selectbox("Select Week:", sorted(df_games['Week'].unique()))
    
    if player_name:
        st.markdown(f"---")
        st.subheader(f"Matchups for Week {selected_week}")
        
        week_games = df_games[df_games['Week'] == selected_week].reset_index()
        
        with st.form(key="picks_form"):
            user_current_picks = {}
            for idx, row in week_games.iterrows():
                game_idx = row['index']
                t1, t2 = row['Team 1'], row['Team 2']
                line = row['Betting Line Winner']
                
                st.markdown(f"**Matchup {idx+1}: {t1} vs. {t2}** | *Line:* `{line}`")
                
                # Check existing pick if any
                existing = df_picks[(df_picks['Player'].str.lower() == player_name.strip().lower()) & 
                                    (df_picks['Game_Index'] == game_idx)]
                default_val = existing['Pick'].values[0] if not existing.empty else t1
                
                choice = st.radio(f"Pick winner for {t1} vs {t2}:", [t1.strip(), t2.strip()], key=f"game_{game_idx}", index=0 if default_val==t1.strip() else 1)
                user_current_picks[game_idx] = choice
                st.markdown("---")
                
            submitted = st.form_submit_button("💾 Save My Picks")
            if submitted:
                # Update or append picks
                global df_picks
                for g_idx, p_choice in user_current_picks.items():
                    # Remove old pick if exists
                    df_picks = df_picks[~((df_picks['Player'].str.lower() == player_name.strip().lower()) & (df_picks['Game_Index'] == g_idx))]
                    # Add new pick
                    new_row = pd.DataFrame({'Week': [selected_week], 'Player': [player_name.strip()], 'Game_Index': [g_idx], 'Pick': [p_choice]})
                    df_picks = pd.concat([df_picks, new_row], ignore_index=True)
                
                df_picks.to_csv(PICKS_FILE, index=False)
                st.success(f"Successfully saved picks for {player_name}!")
    else:
        st.info("Please enter your name above to load and submit your picks.")

# --- TAB 2: LEADERBOARD ---
with tab_leaderboard:
    st.header("Season Standings & Leaderboard")
    
    if df_picks.empty:
        st.warning("No picks submitted yet!")
    else:
        # Calculate scores for all picks
        leaderboard_data = []
        players = df_picks['Player'].unique()
        
        for player in players:
            total_points = 0
            correct_picks = 0
            total_made = 0
            
            player_picks = df_picks[df_picks['Player'] == player]
            for _, pick_row in player_picks.iterrows():
                g_idx = pick_row['Game_Index']
                pick = pick_row['Pick']
                game_row = df_games.loc[g_idx]
                
                pts = calculate_points(game_row, pick)
                total_points += pts
                total_made += 1
                if not pd.isna(game_row['Actual Game Winner']) and pick == game_row['Actual Game Winner']:
                    correct_picks += 1
                    
            leaderboard_data.append({
                'Player': player,
                'Total Points': total_points,
                'Correct Picks': correct_picks,
                'Total Picks Made': total_made
            })
            
        df_lb = pd.DataFrame(leaderboard_data).sort_values(by='Total Points', ascending=False).reset_index(drop=True)
        df_lb.index += 1 # 1-based ranking
        
        st.dataframe(df_lb, use_container_width=True)

# --- TAB 3: RULES & SCORING ---
with tab_rules:
    st.header("📖 Pick'em Rules & Point System")
    st.markdown("""
    Welcome to our custom college football challenge! Here is how scoring works:
    * **2 Points:** Correctly picking a favorite to win.
    * **3 Points:** Correctly picking an underdog when the spread is **7 points or less** ($\le 7$).
    * **4 Points:** Correctly picking a heavy underdog when the spread is **greater than 7 points** ($> 7$).
    * **0 Points:** Incorrect pick.
    """)

# --- TAB 4: ADMIN (UPDATE GAMES & WINNERS) ---
with tab_admin:
    st.header("⚙️ Admin Panel: Update Games & Actual Winners")
    st.markdown("Use this section to input game outcomes once games are played, or add new weeks of games.")
    
    admin_week = st.selectbox("Select Week to Edit:", sorted(df_games['Week'].unique()), key="admin_week")
    
    week_games_idx = df_games[df_games['Week'] == admin_week].index
    
    with st.form("admin_form"):
        updated_winners = {}
        for idx in week_games_idx:
            row = df_games.loc[idx]
            t1, t2 = row['Team 1'].strip(), row['Team 2'].strip()
            current_winner = row['Actual Game Winner']
            opt_list = [None, t1, t2]
            default_idx = 0
            if current_winner in opt_list:
                default_idx = opt_list.index(current_winner)
                
            winner_choice = st.selectbox(f"Winner of {t1} vs {t2}:", options=opt_list, index=default_idx, format_func=lambda x: "Pending / TBD" if pd.isna(x) else x, key=f"winner_{idx}")
            updated_winners[idx] = winner_choice
            
        save_winners = st.form_submit_button("Update Actual Winners")
        if save_winners:
            for idx, w in updated_winners.items():
                df_games.at[idx, 'Actual Game Winner'] = w
            df_games.to_csv(DATA_FILE, index=False)
            st.success("Game outcomes updated successfully! Leaderboard will reflect changes.")
            st.rerun()
            
    st.markdown("---")
    st.subheader("Add a New Game / Week")
    with st.form("add_game_form"):
        new_week = st.number_input("Week Number", min_value=0, max_value=20, value=1)
        team1 = st.text_input("Team 1 Name")
        team2 = st.text_input("Team 2 Name")
        line_winner = st.text_input("Betting Line Winner (e.g., Team 2 -7.5)")
        spread_val = st.number_input("Spread Value (Negative for favorite, or absolute spread)", value=-7.0)
        
        add_btn = st.form_submit_button("Add Game to Schedule")
        if add_btn and team1 and team2:
            new_game_row = pd.DataFrame({
                'Week': [new_week],
                'Team 1': [team1],
                'Team 2': [team2],
                'Betting Line Winner': [line_winner],
                'Spread': [spread_val],
                'Actual Game Winner': [None]
            })
            df_games = pd.concat([df_games, new_game_row], ignore_index=True)
            df_games.to_csv(DATA_FILE, index=False)
            st.success(f"Added {team1} vs {team2} for Week {new_week}!")
            st.rerun()
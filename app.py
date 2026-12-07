import streamlit as st
import pandas as pd
from supabase import create_client, Client

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="KyU Super League | Kirinyaga University",
    page_icon="KYU",
    layout="wide"
)

# --- SUPABASE CONNECTION ---
SUPABASE_URL = "https://nqqxftpbznwrtzdngovk.supabase.co"
SUPABASE_KEY = "sb_publishable_ixSm2HRVY2eoSYL3kdixkg_sPi77OJO"

@st.cache_resource
def init_supabase() -> Client:
    return create_client(SUPABASE_URL, SUPABASE_KEY)

supabase = init_supabase()

# --- CUSTOM STYLING ---
st.markdown("""
    <style>
    .main-header {
        background-color: #0b3d2e;
        padding: 1.2rem;
        border-radius: 8px;
        color: white;
        text-align: center;
        margin-bottom: 1.5rem;
    }
    .main-header h1 { margin: 0; font-size: 1.8rem; }
    .main-header p { margin: 0.3rem 0 0 0; opacity: 0.9; font-size: 0.95rem; }
    </style>
""", unsafe_allow_html=True)

st.markdown("""
    <div class="main-header">
        <h1>⚽ KIRINYAGA UNIVERSITY SUPER LEAGUE</h1>
        <p>Official 14-Team Weekend Football League Standings, Fixtures & Match Analytics</p>
    </div>
""", unsafe_allow_html=True)

# --- SIDEBAR NAVIGATION & RBAC ---
st.sidebar.title("Navigation")
role = st.sidebar.radio("Select Portal:", ["Public Student Portal", "Admin Dashboard"])

# ==========================================
# 1. PUBLIC STUDENT PORTAL (READ-ONLY)
# ==========================================
if role == "Public Student Portal":
    tab1, tab2, tab3, tab4 = st.tabs([
        "🏆 Live Standings",
        "📅 Fixtures & Results",
        "👟 Golden Boot (Top Scorers)",
        "🟥 Suspended Players"
    ])

    # --- TAB 1: LIVE STANDINGS ---
    with tab1:
        st.subheader("League Standings Table")
        standings_res = supabase.table("standings").select(
            "played, won, drawn, lost, gf, ga, gd, points, teams(team_name)"
        ).execute()

        if standings_res.data:
            rows = []
            for item in standings_res.data:
                rows.append({
                    "Team": item["teams"]["team_name"],
                    "MP": item["played"],
                    "W": item["won"],
                    "D": item["drawn"],
                    "L": item["lost"],
                    "GF": item["gf"],
                    "GA": item["ga"],
                    "GD": item["gd"],
                    "PTS": item["points"]
                })
            df_standings = pd.DataFrame(rows).sort_values(
                by=["PTS", "GD", "GF"], ascending=[False, False, False]
            ).reset_index(drop=True)
            df_standings.index = df_standings.index + 1
            df_standings.index.name = "Pos"
            st.dataframe(df_standings, use_container_width=True)
        else:
            st.info("No teams registered yet. Log in as Admin to register the 14 league teams.")

    # --- TAB 2: FIXTURES & RESULTS ---
    with tab2:
        st.subheader("Weekend Fixtures & Match Results")
        teams_data = supabase.table("teams").select("team_id, team_name").execute().data
        team_map = {t["team_id"]: t["team_name"] for t in teams_data}

        fixtures_res = supabase.table("fixtures").select("*").order("match_date", desc=True).execute()
        if fixtures_res.data:
            for f in fixtures_res.data:
                home = team_map.get(f["home_team_id"], "Unknown")
                away = team_map.get(f["away_team_id"], "Unknown")
                if f["status"] == "Completed":
                    st.success(f"**[FT] {home} {f['home_score']} - {f['away_score']} {away}**  |  📅 {f['match_date']}  |  📍 {f['venue']}")
                else:
                    st.info(f"**[UPCOMING] {home} vs {away}**  |  📅 {f['match_date']} at {f['kickoff_time'] or 'TBD'}  |  📍 {f['venue']}")
        else:
            st.info("No fixtures scheduled yet.")

    # --- TAB 3: GOLDEN BOOT ---
    with tab3:
        st.subheader("Top Goal Scorers Leaderboard")
        events_res = supabase.table("match_events").select(
            "event_type, players(full_name, reg_number, teams(team_name))"
        ).eq("event_type", "Goal").execute()

        if events_res.data:
            scorer_counts = {}
            for ev in events_res.data:
                p = ev["players"]
                key = (p["full_name"], p["teams"]["team_name"])
                scorer_counts[key] = scorer_counts.get(key, 0) + 1

            scorer_rows = [
                {"Player": k[0], "Team": k[1], "Goals": v}
                for k, v in scorer_counts.items()
            ]
            df_scorers = pd.DataFrame(scorer_rows).sort_values(by="Goals", ascending=False).reset_index(drop=True)
            df_scorers.index = df_scorers.index + 1
            df_scorers.index.name = "Rank"
            st.dataframe(df_scorers, use_container_width=True)
        else:
            st.info("No goals recorded yet this season.")

    # --- TAB 4: SUSPENDED PLAYERS WATCHLIST ---
    with tab4:
        st.subheader("Suspended / Ineligible Players (3 Yellows or 1 Red Card)")
        sus_res = supabase.table("players").select(
            "full_name, reg_number, yellow_cards, red_cards, teams(team_name)"
        ).eq("is_suspended", True).execute()

        if sus_res.data:
            sus_rows = [{
                "Player Name": p["full_name"],
                "KyU Reg. No.": p["reg_number"],
                "Team": p["teams"]["team_name"],
                "Yellow Cards": p["yellow_cards"],
                "Red Cards": p["red_cards"],
                "Status": "⛔ SUSPENDED FOR NEXT MATCH"
            } for p in sus_res.data]
            st.dataframe(pd.DataFrame(sus_rows), use_container_width=True)
        else:
            st.success("✅ Clean sheet! No players are currently suspended.")

# ==========================================
# 2. ADMIN DASHBOARD (AUTHENTICATED)
# ==========================================
elif role == "Admin Dashboard":
    if "admin_logged_in" not in st.session_state:
        st.session_state.admin_logged_in = False

    if not st.session_state.admin_logged_in:
        st.subheader("🔐 League Official Login")
        with st.form("login_form"):
            username = st.text_input("Admin Username")
            password = st.text_input("Admin Password", type="password")
            submitted = st.form_submit_button("Login")
            if submitted:
                if username == "admin" and password == "kyu2026":
                    st.session_state.admin_logged_in = True
                    st.rerun()
                else:
                    st.error("Invalid credentials. Try username: admin | password: kyu2026")
    else:
        if st.sidebar.button("Logout"):
            st.session_state.admin_logged_in = False
            st.rerun()

        admin_tab1, admin_tab2, admin_tab3, admin_tab4 = st.tabs([
            "1️⃣ Register Teams",
            "2️⃣ Enroll Players",
            "3️⃣ Schedule Fixtures",
            "4️⃣ Log Match Results & Cards"
        ])

        # --- ADMIN TAB 1: REGISTER TEAMS ---
        with admin_tab1:
            st.subheader("Register Competing Team (Max 14 Teams)")
            with st.form("team_form", clear_on_submit=True):
                t_name = st.text_input("Team Name (e.g., School of Pure & Applied FC)")
                c_name = st.text_input("Captain / Coach Name")
                j_color = st.text_input("Primary Jersey Color")
                if st.form_submit_button("Add Team"):
                    if t_name.strip():
                        try:
                            supabase.table("teams").insert({
                                "team_name": t_name.strip(),
                                "coach_name": c_name.strip(),
                                "jersey_color": j_color.strip()
                            }).execute()
                            st.success(f"Team '{t_name}' registered and added to standings!")
                        except Exception as e:
                            st.error(f"Error: {e}")
                    else:
                        st.warning("Please enter a team name.")

        # --- ADMIN TAB 2: ENROLL PLAYERS ---
        with admin_tab2:
            st.subheader("Enroll Player (Unique KyU Reg. No. Enforced)")
            teams = supabase.table("teams").select("team_id, team_name").execute().data
            if teams:
                team_options = {t["team_name"]: t["team_id"] for t in teams}
                with st.form("player_form", clear_on_submit=True):
                    sel_team = st.selectbox("Select Team", list(team_options.keys()))
                    p_name = st.text_input("Player Full Name")
                    reg_no = st.text_input("KyU Student Registration Number (e.g., PA101/G/12345/22)")
                    pos = st.selectbox("Position", ["Goalkeeper", "Defender", "Midfielder", "Forward"])
                    jersey = st.number_input("Jersey Number", min_value=1, max_value=99, value=10)
                    if st.form_submit_button("Register Player"):
                        if p_name.strip() and reg_no.strip():
                            try:
                                supabase.table("players").insert({
                                    "team_id": team_options[sel_team],
                                    "full_name": p_name.strip(),
                                    "reg_number": reg_no.strip().upper(),
                                    "position": pos,
                                    "jersey_no": jersey
                                }).execute()
                                st.success(f"{p_name} ({reg_no.upper()}) registered to {sel_team}!")
                            except Exception:
                                st.error("🚫 Registration Rejected: This Student Registration Number is already registered to another team!")
                        else:
                            st.warning("Full name and student registration number are required.")
            else:
                st.info("Register teams first before enrolling players.")

        # --- ADMIN TAB 3: SCHEDULE FIXTURES ---
        with admin_tab3:
            st.subheader("Schedule Weekend Match")
            teams = supabase.table("teams").select("team_id, team_name").execute().data
            if len(teams) >= 2:
                team_options = {t["team_name"]: t["team_id"] for t in teams}
                with st.form("fixture_form", clear_on_submit=True):
                    col1, col2 = st.columns(2)
                    home_t = col1.selectbox("Home Team", list(team_options.keys()), key="h_team")
                    away_t = col2.selectbox("Away Team", list(team_options.keys()), key="a_team")
                    m_date = st.date_input("Match Date (Saturday / Sunday)")
                    k_time = st.time_input("Kickoff Time")
                    venue = st.text_input("Venue", value="KyU Main Pitch")
                    if st.form_submit_button("Schedule Fixture"):
                        if home_t == away_t:
                            st.error("Home team and Away team cannot be the same.")
                        else:
                            supabase.table("fixtures").insert({
                                "home_team_id": team_options[home_t],
                                "away_team_id": team_options[away_t],
                                "match_date": str(m_date),
                                "kickoff_time": str(k_time),
                                "venue": venue
                            }).execute()
                            st.success(f"Fixture scheduled: {home_t} vs {away_t} on {m_date}")
            else:
                st.info("Register at least 2 teams to schedule a match.")

        # --- ADMIN TAB 4: LOG MATCH RESULTS & CARDS ---
        with admin_tab4:
            st.subheader("Record Match Score & Events (Auto-Updates Table & Suspensions)")
            teams_data = supabase.table("teams").select("team_id, team_name").execute().data
            team_map = {t["team_id"]: t["team_name"] for t in teams_data}
            fixtures = supabase.table("fixtures").select("*").execute().data

            if fixtures:
                fix_labels = {
                    f"Match #{f['match_id']}: {team_map.get(f['home_team_id'])} vs {team_map.get(f['away_team_id'])} ({f['match_date']}) [{f['status']}]": f
                    for f in fixtures
                }
                sel_fix_label = st.selectbox("Select Match", list(fix_labels.keys()))
                sel_fix = fix_labels[sel_fix_label]

                # Update Final Score
                with st.form("score_form"):
                    c1, c2 = st.columns(2)
                    h_score = c1.number_input(f"{team_map.get(sel_fix['home_team_id'])} Score", min_value=0, value=sel_fix["home_score"])
                    a_score = c2.number_input(f"{team_map.get(sel_fix['away_team_id'])} Score", min_value=0, value=sel_fix["away_score"])
                    if st.form_submit_button("Submit Final Score & Update League Table"):
                        supabase.table("fixtures").update({
                            "home_score": h_score,
                            "away_score": a_score,
                            "status": "Completed"
                        }).eq("match_id", sel_fix["match_id"]).execute()
                        st.success("✅ Score saved! League standings automatically recalculated.")

                st.divider()
                st.markdown("**Log Goal, Assist, Yellow Card, or Red Card**")
                match_players = supabase.table("players").select(
                    "player_id, full_name, reg_number, is_suspended, team_id"
                ).in_("team_id", [sel_fix["home_team_id"], sel_fix["away_team_id"]]).execute().data

                if match_players:
                    p_options = {
                        f"{p['full_name']} ({team_map.get(p['team_id'])}) {'[SUSPENDED]' if p['is_suspended'] else ''}": p
                        for p in match_players
                    }
                    with st.form("event_form", clear_on_submit=True):
                        sel_p_label = st.selectbox("Select Player", list(p_options.keys()))
                        ev_type = st.selectbox("Event Type", ["Goal", "Assist", "Yellow Card", "Red Card"])
                        minute = st.number_input("Minute", min_value=1, max_value=120, value=45)
                        if st.form_submit_button("Record Match Event"):
                            chosen_p = p_options[sel_p_label]
                            if chosen_p["is_suspended"]:
                                st.error("⛔ Warning: This player is currently SUSPENDED and ineligible to play!")
                            else:
                                supabase.table("match_events").insert({
                                    "match_id": sel_fix["match_id"],
                                    "player_id": chosen_p["player_id"],
                                    "event_type": ev_type,
                                    "minute": minute
                                }).execute()
                                st.success(f"Recorded {ev_type} for {chosen_p['full_name']} ({minute}').")
                else:
                    st.info("No players enrolled for these two teams yet.")
            else:
                st.info("No fixtures available yet.")

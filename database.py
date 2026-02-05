import sqlite3
import json
import os
from datetime import datetime, date, timedelta
import pandas as pd

DB_FILE = "tracker.db"
ACTIVITIES_JSON = "activities.json"
HABITS_JSON = "habits.json"

def get_connection():
    return sqlite3.connect(DB_FILE, check_same_thread=False)

def init_db():
    conn = get_connection()
    c = conn.cursor()
    
    # Habits Table (Core definitions)
    c.execute('''
        CREATE TABLE IF NOT EXISTS habits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            category TEXT DEFAULT 'General',
            priority TEXT DEFAULT 'Medium', -- Low, Medium, High
            frequency TEXT DEFAULT 'Daily',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            active BOOLEAN DEFAULT 1
        )
    ''')
    
    # Logs Table (Daily records)
    c.execute('''
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            habit_id INTEGER,
            log_date DATE,
            status TEXT DEFAULT 'Completed', -- Completed, Skipped, Failed
            note TEXT,
            mood TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(habit_id) REFERENCES habits(id),
            UNIQUE(habit_id, log_date)
        )
    ''')
    
    conn.commit()
    conn.close()

def migrate_json_data():
    """Migrates data from old JSON files to SQLite if DB is empty."""
    if not os.path.exists(ACTIVITIES_JSON) and not os.path.exists(HABITS_JSON):
        return
        
    conn = get_connection()
    c = conn.cursor()
    
    # Check if DB is already populated
    c.execute("SELECT count(*) FROM habits")
    if c.fetchone()[0] > 0:
        conn.close()
        return

    print("Migrating JSON data to SQLite...")
    
    # 1. Migrate Habits
    habit_map = {} # Name -> ID
    if os.path.exists(HABITS_JSON):
        try:
            with open(HABITS_JSON, 'r') as f:
                habits = json.load(f)
                for h_name in habits:
                    try:
                        c.execute("INSERT INTO habits (name) VALUES (?)", (h_name,))
                        habit_map[h_name] = c.lastrowid
                    except sqlite3.IntegrityError:
                        pass # Duplicate
        except Exception as e:
            print(f"Error migrating habits: {e}")

    # 2. Migrate Activities (Logs)
    if os.path.exists(ACTIVITIES_JSON):
        try:
            with open(ACTIVITIES_JSON, 'r') as f:
                activities = json.load(f)
                for act in activities:
                    name = act.get('name')
                    ts = act.get('timestamp')
                    
                    if not name or not ts:
                        continue
                        
                    # Ensure habit exists
                    if name not in habit_map:
                        c.execute("INSERT INTO habits (name) VALUES (?)", (name,))
                        habit_map[name] = c.lastrowid
                    
                    habit_id = habit_map[name]
                    log_date = datetime.fromisoformat(ts).date()
                    
                    try:
                        c.execute("INSERT INTO logs (habit_id, log_date) VALUES (?, ?)", 
                                  (habit_id, log_date))
                    except sqlite3.IntegrityError:
                        pass # Already logged
        except Exception as e:
            print(f"Error migrating activities: {e}")
            
    conn.commit()
    conn.close()

# --- CRUD Operations ---

def add_habit(name, category="General", priority="Medium"):
    conn = get_connection()
    try:
        conn.execute("INSERT INTO habits (name, category, priority) VALUES (?, ?, ?)", 
                     (name, category, priority))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def delete_habit(habit_id):
    conn = get_connection()
    # logical delete preferred, but physical for simplicity of this project
    conn.execute("DELETE FROM logs WHERE habit_id = ?", (habit_id,))
    conn.execute("DELETE FROM habits WHERE id = ?", (habit_id,))
    conn.commit()
    conn.close()

def update_habit_status(habit_id, log_date, done, note=None, mood=None):
    """Toggles status. If done=True, insert/update. If done=False, delete."""
    conn = get_connection()
    if done:
        # Upsert logic
        conn.execute("""
            INSERT INTO logs (habit_id, log_date, note, mood) 
            VALUES (?, ?, ?, ?)
            ON CONFLICT(habit_id, log_date) DO UPDATE SET
            note=excluded.note, mood=excluded.mood
        """, (habit_id, log_date, note, mood))
    else:
        conn.execute("DELETE FROM logs WHERE habit_id = ? AND log_date = ?", (habit_id, log_date))
    conn.commit()
    conn.close()

def get_all_habits():
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM habits WHERE active=1", conn)
    conn.close()
    return df

def get_logs(start_date, end_date):
    conn = get_connection()
    query = """
        SELECT l.*, h.name as habit_name, h.category, h.priority 
        FROM logs l
        JOIN habits h ON l.habit_id = h.id
        WHERE l.log_date BETWEEN ? AND ?
    """
    df = pd.read_sql(query, conn, params=(start_date, end_date), parse_dates=['log_date'])
    # Normalize to date objects to ensure compatibility with python date objects
    if not df.empty:
        df['log_date'] = df['log_date'].dt.date
    conn.close()
    return df

def get_streak_data(habit_id):
    # Simplified streak calculation
    conn = get_connection()
    dates = pd.read_sql("SELECT log_date FROM logs WHERE habit_id = ? ORDER BY log_date DESC", 
                        conn, params=(habit_id,))
    conn.close()
    
    if dates.empty:
        return 0
    
    dates['log_date'] = pd.to_datetime(dates['log_date']).dt.date
    date_list = dates['log_date'].tolist()
    
    today = date.today()
    streak = 0
    current = today
    
    # Check if done today or yesterday to keep streak alive
    if date_list[0] == today:
        streak = 1
        current = today - timedelta(days=1)
    elif date_list[0] == (today - timedelta(days=1)):
        # Streak continues from yesterday
        current = today - timedelta(days=1)
    else:
        return 0 # Streak broken
        
    # Check backwards
    for d in date_list:
        if d == today: continue # Already handled
        if d == current:
            streak += 1
            current -= timedelta(days=1)
        else:
            break
            
    return streak

def get_global_streak():
    """Calculates the consecutive days where AT LEAST ONE habit was completed."""
    conn = get_connection()
    # Get all unique dates where at least one activity was logged
    dates = pd.read_sql("SELECT DISTINCT log_date FROM logs ORDER BY log_date DESC", conn)
    conn.close()
    
    if dates.empty:
        return 0
    
    dates['log_date'] = pd.to_datetime(dates['log_date']).dt.date
    date_list = dates['log_date'].tolist()
    
    today = date.today()
    streak = 0
    current = today
    
    # Check if done today or yesterday to keep streak alive
    if date_list[0] == today:
        streak = 1
        current = today - timedelta(days=1)
    elif date_list[0] == (today - timedelta(days=1)):
        # Streak continues from yesterday
        current = today - timedelta(days=1)
    else:
        return 0 # Streak broken
        
    # Check backwards
    for d in date_list:
        if d == today: continue # Already handled
        if d == current:
            streak += 1
            current -= timedelta(days=1)
        # If gap > 1 day, streak ends (handled by current decrement)
        elif d < current: 
            break
            
    return streak

# Initialize on import
# Init removed from module level to prevent import side-effects


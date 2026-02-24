#!/usr/bin/env python3
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError
from werkzeug.security import generate_password_hash, check_password_hash
import os
from datetime import datetime, timedelta

# ─── PASSWORD HELPERS ──────────────────────────────────────────────────────────

def hash_password(plain_text):
    """Hash a plain text password using werkzeug pbkdf2."""
    return generate_password_hash(plain_text)

def check_pw(stored, provided):
    """
    Returns True if the provided password matches the stored one.
    Handles BOTH hashed passwords (new) and plain-text passwords (legacy accounts).
    """
    try:
        return check_password_hash(stored, provided)
    except Exception:
        # stored is plain text — legacy account
        return stored == provided

def is_hashed(stored):
    """Returns True if the password is already hashed (not plain text)."""
    return stored.startswith('pbkdf2:') or stored.startswith('scrypt:')

# ─── XP / LEVEL FORMULA ─────────────────────────────────────────────────────
def xp_threshold_for_level(level):
    if level <= 1:
        return 0
    total = 0
    for l in range(1, level):
        total += 25 * (2 ** (l - 1))
    return total

def calculate_level_from_xp(xp):
    level = 1
    while True:
        next_threshold = xp_threshold_for_level(level + 1)
        if xp >= next_threshold:
            level += 1
        else:
            break
    return level

# ─── DB CONNECTION ─────────────────────────────────────────────────────────────
MONGO_URI = os.getenv('MONGODB_URI') or os.getenv('MONGO_URI')

if not MONGO_URI:
    print("WARNING: No MongoDB URI found! Data will NOT persist.")
    MONGO_URI = 'mongodb://localhost:27017/'

try:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    client.admin.command('ping')
    db = client['gayathri_smart_speak']
    users_collection = db['users']
    teachers_collection = db['teachers']
    conversations_collection = db['conversations']
    admins_collection = db['admins']
    print("MongoDB connected successfully!")
except Exception as e:
    print(f"MongoDB connection failed: {e}")
    client = None
    db = None
    users_collection = None
    teachers_collection = None
    conversations_collection = None
    admins_collection = None

# ─── BADGES ──────────────────────────────────────────────────────────────────
ALL_BADGES = {
    # ── Level badges ──
    'level_2':    {'name':'Rising Star',          'icon':'🌱','desc':'Reach Level 2',                        'type':'level',                  'req':2},
    'level_5':    {'name':'High Flyer',           'icon':'🌠','desc':'Reach Level 5',                        'type':'level',                  'req':5},
    'level_10':   {'name':'Galaxy Brain',         'icon':'🏆','desc':'Reach Level 10',                       'type':'level',                  'req':10},
    'level_15':   {'name':'Language Legend',      'icon':'💎','desc':'Reach Level 15',                       'type':'level',                  'req':15},
    'level_20':   {'name':'Grandmaster',          'icon':'👑','desc':'Reach Level 20',                       'type':'level',                  'req':20},
    # ── XP badges ──
    'xp_25':      {'name':'First Steps',          'icon':'✨','desc':'Earn your first 25 XP',                'type':'total_xp',               'req':25},
    'xp_100':     {'name':'Century Club',         'icon':'💯','desc':'Earn 100 XP',                         'type':'total_xp',               'req':100},
    'xp_500':     {'name':'XP Hunter',            'icon':'🎯','desc':'Earn 500 XP',                         'type':'total_xp',               'req':500},
    'xp_1000':    {'name':'XP Titan',             'icon':'🚀','desc':'Earn 1000 XP',                        'type':'total_xp',               'req':1000},
    'xp_2500':    {'name':'XP Overlord',          'icon':'⚡','desc':'Earn 2500 XP',                        'type':'total_xp',               'req':2500},
    # ── Conversation badges ──
    'conv_5':     {'name':'Icebreaker',           'icon':'💬','desc':'Have 5 English conversations',         'type':'conversation_count',     'req':5},
    'conv_25':    {'name':'Chatterbox',           'icon':'🗣️','desc':'Have 25 conversations',               'type':'conversation_count',     'req':25},
    'conv_100':   {'name':'Conversation King',    'icon':'👑','desc':'Have 100 conversations',               'type':'conversation_count',     'req':100},
    # ── Roleplay badges ──
    'roleplay_5': {'name':'Scene Stealer',        'icon':'🎭','desc':'Complete 5 roleplay sessions',         'type':'roleplay_count',         'req':5},
    'roleplay_20':{'name':'Drama Star',           'icon':'🎬','desc':'Complete 20 roleplay sessions',        'type':'roleplay_count',         'req':20},
    'roleplay_50':{'name':'Method Actor',         'icon':'🎪','desc':'Complete 50 roleplay sessions',        'type':'roleplay_count',         'req':50},
    # ── Repeat badges ──
    'repeat_10':  {'name':'Echo Chamber',         'icon':'🔁','desc':'Repeat 10 sentences correctly',        'type':'repeat_count',           'req':10},
    'repeat_50':  {'name':'Parrot Pro',           'icon':'🎤','desc':'Repeat 50 sentences correctly',        'type':'repeat_count',           'req':50},
    'repeat_200': {'name':'Human Recorder',       'icon':'🌟','desc':'Repeat 200 sentences correctly',       'type':'repeat_count',           'req':200},
    # ── Spelling badges ──
    'spell_5':    {'name':'Spelling Bee Rookie',  'icon':'🐝','desc':'Spell 5 words correctly',              'type':'spelling_count',         'req':5},
    'spell_25':   {'name':'Word Wizard',          'icon':'📝','desc':'Spell 25 words correctly',             'type':'spelling_count',         'req':25},
    'spell_100':  {'name':'Spelling Champion',    'icon':'📚','desc':'Spell 100 words correctly',            'type':'spelling_count',         'req':100},
    # ── Vocabulary badges ──
    'vocab_10':   {'name':'Word Explorer',        'icon':'📖','desc':'Look up 10 word meanings',             'type':'vocabulary_count',       'req':10},
    'vocab_50':   {'name':'Dictionary Diver',     'icon':'🔍','desc':'Look up 50 word meanings',             'type':'vocabulary_count',       'req':50},
    'vocab_100':  {'name':'Vocab Virtuoso',       'icon':'🧠','desc':'Look up 100 word meanings',            'type':'vocabulary_count',       'req':100},
    # ── Pronunciation badges ──
    'perfect_5':  {'name':'Silver Tongue',        'icon':'💫','desc':'Score 80%+ pronunciation 5 times',     'type':'high_pronunciation_count','req':5},
    'perfect_25': {'name':'Accent Ace',           'icon':'⭐','desc':'Score 80%+ pronunciation 25 times',    'type':'high_pronunciation_count','req':25},
    'perfect_100':{'name':'Golden Voice',         'icon':'🎙️','desc':'Score 80%+ pronunciation 100 times',  'type':'high_pronunciation_count','req':100},
    # ── Word Puzzle badges ──
    'puzzle_1':   {'name':'First Piece Found',    'icon':'🧩','desc':'Complete your first Word Puzzle round', 'type':'word_puzzle_count',      'req':1},
    'puzzle_10':  {'name':'Puzzle Prodigy',       'icon':'🔮','desc':'Complete 10 Word Puzzle rounds',        'type':'word_puzzle_count',      'req':10},
    'puzzle_30':  {'name':'Jigsaw Genius',        'icon':'🧠','desc':'Complete 30 Word Puzzle rounds',        'type':'word_puzzle_count',      'req':30},
    'puzzle_hard_5':{'name':'Hard Mode Hero',     'icon':'🔥','desc':'Complete 5 hard Word Puzzle rounds',    'type':'word_puzzle_hard_count', 'req':5},
    # ── Grammar Galaxy badges ──
    'grammar_1':  {'name':'Starship Cadet',       'icon':'🚀','desc':'Complete your first Grammar session',   'type':'grammar_count',          'req':1},
    'grammar_10': {'name':'Nebula Navigator',     'icon':'🌌','desc':'Complete 10 Grammar sessions',          'type':'grammar_count',          'req':10},
    'grammar_30': {'name':'Cosmic Commander',     'icon':'🛸','desc':'Complete 30 Grammar sessions',          'type':'grammar_count',          'req':30},
    'grammar_acc':{'name':'Precision Pilot',      'icon':'🎯','desc':'Score 80%+ grammar accuracy 10 times', 'type':'grammar_perfect_count',  'req':10},
}

def init_user_achievements():
    return {
        'badges_earned': [], 'daily_login_streak': 0, 'max_login_streak': 0,
        'last_login': None, 'conversation_count': 0, 'roleplay_count': 0,
        'repeat_count': 0, 'spelling_count': 0, 'vocabulary_count': 0,
        'high_pronunciation_count': 0, 'challenge_streak': 0,
        'word_puzzle_count': 0, 'word_puzzle_hard_count': 0,
        'grammar_count': 0, 'grammar_perfect_count': 0
    }

def check_and_award_badges(user_id):
    if users_collection is None: return []
    try:
        user = users_collection.find_one({'_id': user_id})
        if not user: return []
        achievements = user.get('achievements', init_user_achievements())
        if not isinstance(achievements, dict):
            achievements = init_user_achievements()
            users_collection.update_one({'_id': user_id}, {'$set': {'achievements': achievements}})
        earned = achievements.get('badges_earned', [])
        if not isinstance(earned, list): earned = []
        new_badges = []
        for bid, badge in ALL_BADGES.items():
            if bid in earned: continue
            vt = badge['type']
            req = badge['req']
            if vt == 'level': current = user.get('level', 1)
            elif vt == 'total_xp': current = user.get('total_xp', 0)
            else: current = achievements.get(vt, 0) if isinstance(achievements, dict) else 0
            if isinstance(current, (int, float)) and current >= req: new_badges.append(bid)
        if new_badges:
            earned.extend(new_badges)
            users_collection.update_one({'_id': user_id}, {'$set': {'achievements.badges_earned': earned}})
        return new_badges
    except Exception as e:
        print(f"Badge check error: {e}"); return []

def update_login_streak(user_id):
    if users_collection is None: return
    try:
        user = users_collection.find_one({'_id': user_id})
        if not user: return
        achievements = user.get('achievements', init_user_achievements())
        if not isinstance(achievements, dict):
            achievements = init_user_achievements()
            users_collection.update_one({'_id': user_id}, {'$set': {'achievements': achievements}})
        today = datetime.now().strftime('%Y-%m-%d')
        last_login = achievements.get('last_login')
        if last_login == today: return
        streak = achievements.get('daily_login_streak', 0)
        yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        streak = streak + 1 if last_login == yesterday else 1
        max_streak = max(streak, achievements.get('max_login_streak', 0))
        users_collection.update_one({'_id': user_id}, {'$set': {
            'achievements.daily_login_streak': streak,
            'achievements.max_login_streak': max_streak,
            'achievements.last_login': today
        }})
        check_and_award_badges(user_id)
    except Exception as e:
        print(f"Login streak error: {e}")

def increment_activity(user_id, activity_type, amount=1):
    if users_collection is None: return
    try:
        field = f'achievements.{activity_type}_count'
        users_collection.update_one({'_id': user_id}, {'$inc': {field: amount}})
        check_and_award_badges(user_id)
    except Exception as e:
        print(f"Activity error: {e}")

def log_mistake(user_id, mistake_type, mistake_data):
    if users_collection is None: return
    try:
        user = users_collection.find_one({'_id': user_id})
        if not user: return
        mistakes = user.get('mistakes', {'pronunciation':[],'spelling':[],'vocabulary':[],'word_puzzle':[],'total':0})
        entry = {'data': mistake_data, 'time': datetime.now().strftime('%Y-%m-%d %H:%M')}
        if mistake_type not in mistakes:
            mistakes[mistake_type] = []
        mistakes[mistake_type].append(entry)
        mistakes[mistake_type] = mistakes[mistake_type][-50:]
        mistakes['total'] = mistakes.get('total', 0) + 1
        users_collection.update_one({'_id': user_id}, {'$set': {'mistakes': mistakes}})
    except Exception as e:
        print(f"Mistake log error: {e}")

def get_week_key():
    """Return ISO week key in IST (UTC+5:30) so the weekly reset always happens
    at midnight Monday IST, not midnight UTC (which is 5:30 AM IST)."""
    from datetime import timezone, timedelta
    IST = timezone(timedelta(hours=5, minutes=30))
    now = datetime.now(IST)
    return f"{now.isocalendar()[0]}-W{now.isocalendar()[1]:02d}"

def update_weekly_xp(user_id, xp_to_add):
    """Increment this week's XP. Automatically resets when a new week begins.
    Uses current_week_key + current_week_xp fields — no backfill corruption possible."""
    if users_collection is None or xp_to_add <= 0: return
    try:
        week = get_week_key()
        user = users_collection.find_one({'_id': user_id}, {'current_week_key': 1, 'current_week_xp': 1})
        if not user: return
        if user.get('current_week_key') == week:
            # Same week — just increment
            users_collection.update_one({'_id': user_id},
                {'$inc': {'current_week_xp': xp_to_add}})
        else:
            # New week — reset and start fresh
            users_collection.update_one({'_id': user_id},
                {'$set': {'current_week_key': week, 'current_week_xp': xp_to_add}})
    except Exception as e:
        print(f"Weekly XP update error: {e}")

# All possible challenge templates keyed by unlock level requirement
_CHALLENGE_POOL = [
    # Level 1 – Conversations (enough variety to avoid repeats)
    {'type':'practice',  'label':'Have 3 Conversation exchanges',          'target':3,  'xp':4,  'req_level':1},
    {'type':'practice',  'label':'Have 5 Conversation exchanges',          'target':5,  'xp':5,  'req_level':1},
    {'type':'practice',  'label':'Have 8 Conversation exchanges',          'target':8,  'xp':8,  'req_level':1},
    {'type':'practice',  'label':'Complete 2 full Conversations',          'target':2,  'xp':4,  'req_level':1},
    {'type':'practice',  'label':'Start a Conversation today',             'target':1,  'xp':3,  'req_level':1},
    # Level 2 – Roleplay
    {'type':'practice',  'label':'Complete 3 Roleplay exchanges',          'target':3,  'xp':5,  'req_level':2},
    {'type':'practice',  'label':'Complete 5 Roleplay exchanges',          'target':5,  'xp':6,  'req_level':2},
    {'type':'practice',  'label':'Try 2 different Roleplay scenarios',     'target':2,  'xp':5,  'req_level':2},
    # Level 3 – Word Meanings
    {'type':'learning',  'label':'Look up 3 new Word Meanings',            'target':3,  'xp':3,  'req_level':3},
    {'type':'learning',  'label':'Look up 5 Word Meanings',                'target':5,  'xp':4,  'req_level':3},
    {'type':'learning',  'label':'Look up 10 Word Meanings',               'target':10, 'xp':5,  'req_level':3},
    # Level 4 – Repeat After Me
    {'type':'mastery',   'label':'Repeat 3 sentences without mistakes',    'target':3,  'xp':4,  'req_level':4},
    {'type':'mastery',   'label':'Repeat 5 sentences correctly',           'target':5,  'xp':5,  'req_level':4},
    {'type':'mastery',   'label':'Repeat 8 sentences correctly',           'target':8,  'xp':7,  'req_level':4},
    # Level 5 – Spell Bee
    {'type':'mastery',   'label':'Spell 3 words correctly in Spell Bee',   'target':3,  'xp':5,  'req_level':5},
    {'type':'mastery',   'label':'Spell 5 words correctly in Spell Bee',   'target':5,  'xp':6,  'req_level':5},
    {'type':'mastery',   'label':'Spell 8 words without a mistake',        'target':8,  'xp':8,  'req_level':5},
    # Level 6 – Word Puzzle
    {'type':'learning',  'label':'Complete 1 Word Puzzle round',           'target':1,  'xp':6,  'req_level':6},
    {'type':'learning',  'label':'Complete 2 Word Puzzle rounds',          'target':2,  'xp':10, 'req_level':6},
    {'type':'learning',  'label':'Finish a Hard Word Puzzle',              'target':1,  'xp':8,  'req_level':6},
    # Level 7 – Grammar Galaxy
    {'type':'learning',  'label':'Complete 3 Grammar sessions',            'target':3,  'xp':8,  'req_level':7},
    {'type':'learning',  'label':'Complete 5 Grammar sessions',            'target':5,  'xp':12, 'req_level':7},
    {'type':'learning',  'label':'Finish a Grammar Boss Level',            'target':1,  'xp':10, 'req_level':7},
]

CHALLENGE_GENERATOR_VERSION = 2  # bump this to force-regenerate all users' challenges

def _generate_weekly_challenges(user_level):
    """Pick 3 varied challenges using ISO week number (IST) as seed so challenges change
    every Monday but stay consistent within the same week.
    Ensures one challenge from each type (practice / learning / mastery) when possible."""
    import random
    from datetime import date, datetime, timezone, timedelta
    IST = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(IST)
    iso = now_ist.isocalendar()
    week_seed = iso[0] * 100 + iso[1]  # e.g. 202609
    rng = random.Random(week_seed + user_level * 1000)

    available = [c for c in _CHALLENGE_POOL if c['req_level'] <= user_level]
    if len(available) < 3:
        available = _CHALLENGE_POOL[:6]

    # Try to pick one of each type for variety
    by_type = {}
    for c in available:
        by_type.setdefault(c['type'], []).append(c)
    
    shuffled_types = list(by_type.keys())
    rng.shuffle(shuffled_types)
    
    chosen = []
    for t in shuffled_types:
        if len(chosen) >= 3:
            break
        opts = by_type[t]
        rng.shuffle(opts)
        chosen.append(opts[0])
    
    # Fill any remaining slots
    remaining = [c for c in available if c not in chosen]
    rng.shuffle(remaining)
    for c in remaining:
        if len(chosen) >= 3:
            break
        chosen.append(c)

    result = {}
    for i, c in enumerate(chosen[:3], 1):
        result[f'challenge{i}'] = {
            'type': c['type'], 'label': c['label'],
            'target': c['target'], 'current': 0,
            'completed': False, 'xp': c['xp']
        }
    return result

def get_daily_challenges(user_id):
    if users_collection is None: return None
    try:
        user = users_collection.find_one({'_id': user_id})
        if not user: return None
        current_week = get_week_key()
        challenges = user.get('daily_challenges', {})
        week_changed    = challenges.get('week') != current_week
        version_changed = challenges.get('gen_version', 0) != CHALLENGE_GENERATOR_VERSION
        if week_changed or version_changed:
            streak   = challenges.get('streak', 0)
            # Only count streak if the week actually rolled over AND all were done
            all_done = challenges.get('completed_today', 0) == 3
            new_streak = (streak + 1 if all_done else 0) if week_changed else streak
            user_level = user.get('level', 1)
            weekly = _generate_weekly_challenges(user_level)
            challenges = {
                'week': current_week,
                'gen_version': CHALLENGE_GENERATOR_VERSION,
                **weekly,
                'completed_today': 0,
                'streak': new_streak
            }
            if new_streak >= 7:
                users_collection.update_one({'_id': user_id}, {'$set': {'achievements.challenge_streak': new_streak}})
                check_and_award_badges(user_id)
            users_collection.update_one({'_id': user_id}, {'$set': {'daily_challenges': challenges}})
        return challenges
    except Exception as e:
        print(f"Weekly challenges error: {e}"); return None

def update_challenge_progress(user_id, challenge_type, increment=1):
    if users_collection is None: return 0
    try:
        challenges = get_daily_challenges(user_id)
        if not challenges: return 0
        xp_earned = 0
        type_map = {'practice': 'challenge1', 'learning': 'challenge2', 'mastery': 'challenge3'}
        key = type_map.get(challenge_type)
        if key and not challenges[key]['completed']:
            challenges[key]['current'] = min(challenges[key]['target'], challenges[key]['current'] + increment)
            if challenges[key]['current'] >= challenges[key]['target']:
                challenges[key]['completed'] = True
                challenges['completed_today'] = challenges.get('completed_today', 0) + 1
                xp_earned += challenges[key]['xp']
                # Only award the all-3-complete bonus at the moment the 3rd challenge is just completed
                if challenges.get('completed_today', 0) == 3:
                    xp_earned += 10
        users_collection.update_one({'_id': user_id}, {'$set': {'daily_challenges': challenges}})
        if xp_earned > 0:
            cur_user = users_collection.find_one({'_id': user_id})
            if cur_user:
                new_xp = cur_user.get('total_xp', 0) + xp_earned
                new_level = calculate_level_from_xp(new_xp)
                users_collection.update_one({'_id': user_id}, {'$set': {'total_xp': new_xp, 'level': new_level}})
                check_and_award_badges(user_id)
        return xp_earned
    except Exception as e:
        print(f"Challenge update error: {e}"); return 0

def get_weekly_leaderboard(selected_class, selected_division=""):
    if users_collection is None: return []
    try:
        week = get_week_key()
        all_docs = list(users_collection.find({}))
        selected_class_str = str(selected_class).strip()
        selected_div_str = str(selected_division).strip().upper()
        students = []
        for s in all_docs:
            student_class = str(s.get('class', '')).strip()
            student_div   = str(s.get('division', '')).strip().upper()
            user_type     = s.get('user_type', 'student')
            if user_type == 'teacher': continue
            if student_class.lower() != selected_class_str.lower(): continue
            if selected_div_str and student_div != selected_div_str: continue
            students.append(s)
        lb = []
        for s in students:
            # Use current_week_xp (resets automatically each week via update_weekly_xp)
            # Fall back to weekly_xp dict for users who haven't earned XP yet this week
            if s.get('current_week_key') == week:
                weekly_xp = s.get('current_week_xp', 0)
            else:
                weekly_xp = 0  # new week started, no XP earned yet
            lb.append({
                'user_id': str(s.get('_id', '')),
                'name': s.get('name', s.get('username', 'Unknown')),
                'xp': s.get('total_xp', 0),
                'weekly_xp': weekly_xp,
                'level': s.get('level', 1),
                'badges': len(s.get('achievements', {}).get('badges_earned', [])),
                'division': s.get('division', '')
            })
        lb.sort(key=lambda x: (x['weekly_xp'], x['xp']), reverse=True)
        for i, e in enumerate(lb): e['rank'] = i + 1
        return lb
    except Exception as e:
        print(f"Leaderboard error: {e}"); return []

# ─── USER CRUD ───────────────────────────────────────────────────────────────

def create_user(user_id, username, password, user_type='student'):
    """Create a new student. Password is hashed automatically."""
    if users_collection is None: return None
    try:
        user = {
            '_id': user_id,
            'username': username,
            'password': hash_password(password),   # ← hashed
            'user_type': user_type,
            'total_xp': 0,
            'total_stars': 0,
            'level': 1,
            'created_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'last_active': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'mode_stats': {},
            'achievements': init_user_achievements(),
            'mistakes': {'pronunciation':[],'spelling':[],'vocabulary':[],'total':0},
            'daily_challenges': {},
            'security_question': None,    # set via /set-security-question
            'security_answer': None       # stored hashed
        }
        users_collection.insert_one(user)
        return user
    except DuplicateKeyError: return None
    except Exception as e: print(f"Create user error: {e}"); return None

def get_user_by_id(user_id):
    if users_collection is None: return None
    try: return users_collection.find_one({'_id': user_id})
    except Exception: return None

def get_user_by_username(username):
    if users_collection is None: return None
    try: return users_collection.find_one({'username': username})
    except Exception: return None

def update_user(user_id, update_data):
    if users_collection is None: return False
    try:
        update_data['last_active'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        users_collection.update_one({'_id': user_id}, {'$set': update_data})
        return True
    except Exception as e: print(f"Update user error: {e}"); return False

def rehash_user_password(user_id, plain_password):
    """Rehash a legacy plain-text password and save it."""
    if users_collection is None: return
    try:
        users_collection.update_one({'_id': user_id}, {'$set': {'password': hash_password(plain_password)}})
    except Exception as e:
        print(f"Rehash error: {e}")

def update_user_xp(user_id, xp, level, stars=None):
    if users_collection is None: return False
    try:
        data = {'total_xp': xp, 'level': level, 'last_active': datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
        if stars is not None: data['total_stars'] = stars
        users_collection.update_one({'_id': user_id}, {'$set': data})
        check_and_award_badges(user_id)
        return True
    except Exception as e: print(f"Update XP error: {e}"); return False

def update_user_mode_stats(user_id, mode, stars_earned):
    if users_collection is None: return False
    try:
        users_collection.update_one(
            {'_id': user_id},
            {'$inc': {f'mode_stats.{mode}.stars': stars_earned, f'mode_stats.{mode}.sessions': 1},
             '$set': {'last_active': datetime.now().strftime("%Y-%m-%d %H:%M:%S")}},
            upsert=True
        )
        return True
    except Exception: return False

def get_all_users():
    if users_collection is None: return []
    try: return list(users_collection.find({'user_type': 'student'}))
    except Exception: return []

# ─── SECURITY QUESTION ──────────────────────────────────────────────────────

SECURITY_QUESTIONS = [
    "What is the name of your first pet?",
    "What is your favourite colour?",
    "What is the name of your best friend?",
    "What is your mother's first name?",
    "What city were you born in?",
    "What is your favourite food?",
    "What is the name of your school?",
    "What is your favourite animal?",
]

def set_security_question(user_id, question, answer_plain):
    """Save a student's security question with hashed answer."""
    if users_collection is None: return False
    try:
        users_collection.update_one(
            {'_id': user_id},
            {'$set': {
                'security_question': question,
                'security_answer': hash_password(answer_plain.strip().lower())
            }}
        )
        return True
    except Exception as e:
        print(f"Set security question error: {e}"); return False

def verify_security_answer(user_id, question, answer_plain):
    """
    Verify a student's security question answer.
    Returns True only if both the question AND the answer match.
    """
    if users_collection is None: return False
    try:
        user = users_collection.find_one({'_id': user_id})
        if not user: return False
        if user.get('security_question') != question: return False
        stored_answer = user.get('security_answer')
        if not stored_answer: return False
        return check_pw(stored_answer, answer_plain.strip().lower())
    except Exception as e:
        print(f"Verify security answer error: {e}"); return False

def reset_student_password_by_security(user_id, new_password):
    """Self-service password reset after security question verification."""
    if users_collection is None: return False
    try:
        users_collection.update_one(
            {'_id': user_id},
            {'$set': {'password': hash_password(new_password)}}
        )
        return True
    except Exception as e:
        print(f"Self-service reset error: {e}"); return False

def get_user_security_question(user_id):
    """Returns the question string or None if not set."""
    if users_collection is None: return None
    try:
        user = users_collection.find_one({'_id': user_id})
        return user.get('security_question') if user else None
    except Exception:
        return None

# ─── TEACHER CRUD ──────────────────────────────────────────────────────────

def create_teacher(teacher_id, username, password):
    """Password is hashed automatically."""
    if teachers_collection is None: return None
    try:
        teacher = {
            '_id': teacher_id,
            'username': username,
            'password': hash_password(password),   # ← hashed
            'created_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'last_active': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        teachers_collection.insert_one(teacher)
        return teacher
    except DuplicateKeyError: return None
    except Exception as e: print(f"Create teacher error: {e}"); return None

def get_teacher_by_username(username):
    if teachers_collection is None: return None
    try: return teachers_collection.find_one({'username': username})
    except Exception: return None

def get_teacher_by_id(teacher_id):
    if teachers_collection is None: return None
    try: return teachers_collection.find_one({'_id': teacher_id})
    except Exception: return None

def update_teacher(teacher_id, update_data):
    if teachers_collection is None: return False
    try:
        update_data['last_active'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        teachers_collection.update_one({'_id': teacher_id}, {'$set': update_data})
        return True
    except Exception: return False

def rehash_teacher_password(teacher_id, plain_password):
    """Rehash a legacy plain-text teacher password."""
    if teachers_collection is None: return
    try:
        teachers_collection.update_one({'_id': teacher_id}, {'$set': {'password': hash_password(plain_password)}})
    except Exception as e:
        print(f"Teacher rehash error: {e}")

# ─── TEACHER PASSWORD RESET REQUESTS ────────────────────────────────────────

def request_teacher_password_reset(teacher_id):
    """Teacher submits a password reset request visible to admin."""
    if teachers_collection is None: return False
    try:
        teachers_collection.update_one(
            {'_id': teacher_id},
            {'$set': {
                'password_reset_requested': True,
                'password_reset_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }}
        )
        return True
    except Exception as e:
        print(f"Teacher password reset request error: {e}"); return False

def get_teachers_requesting_password_reset():
    """Admin — get all teachers who have a pending password reset request."""
    if teachers_collection is None: return []
    try:
        return list(teachers_collection.find({'password_reset_requested': True}))
    except Exception as e:
        print(f"Get reset requests error: {e}"); return []

def clear_password_reset_request(teacher_id):
    """Admin — clear the flag after resetting the password."""
    if teachers_collection is None: return False
    try:
        teachers_collection.update_one(
            {'_id': teacher_id},
            {'$unset': {'password_reset_requested': '', 'password_reset_at': ''}}
        )
        return True
    except Exception: return False

# ─── CONVERSATION ────────────────────────────────────────────────────────────

def save_conversation(user_id, mode, conversation_text):
    """
    Save conversation context with per-mode trimming:
      conversation       → keep last 100 lines (50 exchanges)
      roleplay_<type>    → keep last 50 lines  (25 exchanges)
    """
    if conversations_collection is None: return False
    try:
        msgs = conversation_text.strip().split('\n') if conversation_text else []
        # Determine trim limit by mode
        if mode == 'conversation':
            limit = 100
        else:
            limit = 50   # all roleplay_* modes
        if len(msgs) > limit:
            conversation_text = '\n'.join(msgs[-limit:])
        conversations_collection.update_one(
            {'user_id': user_id},
            {'$set': {
                f'conversations.{mode}': conversation_text,
                'updated_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }},
            upsert=True
        )
        return True
    except Exception as e:
        print(f"Save conv error: {e}"); return False

def get_conversation(user_id, mode):
    if conversations_collection is None: return ''
    try:
        doc = conversations_collection.find_one({'user_id': user_id})
        if doc and 'conversations' in doc:
            return doc['conversations'].get(mode, '')
        return ''
    except Exception: return ''

def delete_conversation(user_id, mode):
    if conversations_collection is None: return False
    try:
        conversations_collection.update_one(
            {'user_id': user_id},
            {'$unset': {f'conversations.{mode}': ''}}
        )
        return True
    except Exception: return False

# ─── DB UTILS ────────────────────────────────────────────────────────────────

def check_connection():
    return client is not None and db is not None

def get_database_stats():
    if db is None: return None
    try:
        return {
            'users': users_collection.count_documents({}) if users_collection is not None else 0,
            'teachers': teachers_collection.count_documents({}) if teachers_collection is not None else 0
        }
    except Exception: return None

# ─── ADMIN CRUD ──────────────────────────────────────────────────────────────

def create_admin(admin_id, username, password, pre_hashed=False):
    """Create admin. Pass pre_hashed=True if password is already hashed."""
    if admins_collection is None: return None
    try:
        admin = {
            '_id': admin_id,
            'username': username,
            'password': password if pre_hashed else hash_password(password),
            'role': 'admin',
            'created_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'last_active': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        admins_collection.insert_one(admin)
        return admin
    except DuplicateKeyError: return None
    except Exception as e: print(f"Create admin error: {e}"); return None

def get_admin_by_username(username):
    if admins_collection is None: return None
    try: return admins_collection.find_one({'username': username})
    except Exception: return None

def get_admin_by_id(admin_id):
    if admins_collection is None: return None
    try: return admins_collection.find_one({'_id': admin_id})
    except Exception: return None

def update_admin(admin_id, update_data):
    if admins_collection is None: return False
    try:
        update_data['last_active'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        admins_collection.update_one({'_id': admin_id}, {'$set': update_data})
        return True
    except Exception: return False

def ensure_default_admin():
    """Create the default admin account if none exists (password is hashed)."""
    if admins_collection is None: return
    try:
        if admins_collection.count_documents({}) == 0:
            create_admin('admin_001', 'admin', 'admin123')
            print("[ADMIN] Default admin created: username=admin, password=admin123")
        else:
            # Migrate any plain-text admin passwords
            for admin in admins_collection.find({}):
                pw = admin.get('password', '')
                if pw and not is_hashed(pw):
                    admins_collection.update_one(
                        {'_id': admin['_id']},
                        {'$set': {'password': hash_password(pw)}}
                    )
                    print(f"[ADMIN] Rehashed password for admin: {admin.get('username')}")
            count = admins_collection.count_documents({})
            print(f"[ADMIN] {count} admin(s) found.")
    except Exception as e:
        print(f"[ADMIN] Error ensuring default admin: {e}")

# ─── TEACHER SIGNUP REQUESTS ─────────────────────────────────────────────────

def create_teacher_request(teacher_id, username, password, name):
    """Pending teacher signup — password is hashed on save."""
    if teachers_collection is None: return None
    try:
        teacher = {
            '_id': teacher_id,
            'username': username,
            'password': hash_password(password),   # ← hashed
            'name': name,
            'status': 'pending',
            'created_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'last_active': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        teachers_collection.insert_one(teacher)
        return teacher
    except DuplicateKeyError: return None
    except Exception as e: print(f"Create teacher request error: {e}"); return None

def approve_teacher(teacher_id):
    if teachers_collection is None: return False
    try:
        teachers_collection.update_one({'_id': teacher_id}, {'$set': {'status': 'approved'}})
        return True
    except Exception: return False

def reject_teacher(teacher_id):
    if teachers_collection is None: return False
    try:
        teachers_collection.update_one({'_id': teacher_id}, {'$set': {'status': 'rejected'}})
        return True
    except Exception: return False

def get_all_teachers():
    if teachers_collection is None: return []
    try: return list(teachers_collection.find({}))
    except Exception: return []

def get_pending_teachers():
    if teachers_collection is None: return []
    try: return list(teachers_collection.find({'status': 'pending'}))
    except Exception: return []

def delete_teacher(teacher_id):
    if teachers_collection is None: return False
    try:
        teachers_collection.delete_one({'_id': teacher_id})
        return True
    except Exception: return False

def delete_user(user_id):
    if users_collection is None: return False
    try:
        users_collection.delete_one({'_id': user_id})
        return True
    except Exception: return False

def admin_reset_user_password(user_id, new_password):
    """Admin resets student password — new password is hashed."""
    if users_collection is None: return False
    try:
        users_collection.update_one(
            {'_id': user_id},
            {'$set': {'password': hash_password(new_password)}}
        )
        return True
    except Exception: return False

def admin_reset_teacher_password(teacher_id, new_password):
    """Admin resets teacher password — new password is hashed and reset request cleared."""
    if teachers_collection is None: return False
    try:
        teachers_collection.update_one(
            {'_id': teacher_id},
            {'$set': {'password': hash_password(new_password)},
             '$unset': {'password_reset_requested': '', 'password_reset_at': ''}}
        )
        return True
    except Exception: return False

# ─── MIGRATION HELPERS ───────────────────────────────────────────────────────

def migrate_all_users_levels_and_badges():
    if users_collection is None:
        print("Migration skipped – no DB connection.")
        return {'migrated': 0, 'errors': 0}
    migrated = 0; errors = 0
    try:
        all_users = list(users_collection.find({'user_type': {'$ne': 'teacher'}}))
        for user in all_users:
            try:
                uid = user['_id']
                correct_level = calculate_level_from_xp(user.get('total_xp', 0))
                updates = {'level': correct_level}
                achievements = user.get('achievements', init_user_achievements())
                if not isinstance(achievements, dict):
                    updates['achievements'] = init_user_achievements()
                # Ensure security fields exist for old accounts
                if 'security_question' not in user:
                    updates['security_question'] = None
                if 'security_answer' not in user:
                    updates['security_answer'] = None
                users_collection.update_one({'_id': uid}, {'$set': updates})
                check_and_award_badges(uid)
                migrated += 1
            except Exception as e:
                print(f"Migration error for user {user.get('_id')}: {e}"); errors += 1
    except Exception as e:
        print(f"Migration fetch error: {e}"); errors += 1
    print(f"[MIGRATION] Levels + badges for {migrated} users ({errors} errors).")
    return {'migrated': migrated, 'errors': errors}

def backfill_weekly_xp():
    """Migration: ensure all users have the current_week_key + current_week_xp fields.
    These replace the old weekly_xp dict and cannot be corrupted by startup seeding."""
    if users_collection is None: return
    try:
        week = get_week_key()
        migrated = 0
        for user in list(users_collection.find({'user_type': {'$ne': 'teacher'}})):
            needs_update = {}
            if 'current_week_key' not in user:
                needs_update['current_week_key'] = week
                needs_update['current_week_xp'] = 0
            if needs_update:
                users_collection.update_one({'_id': user['_id']}, {'$set': needs_update})
                migrated += 1
        if migrated:
            print(f"[MIGRATE] Added current_week fields for {migrated} students")
    except Exception as e:
        print(f"[BACKFILL] Error: {e}")

if __name__ != "__main__":
    if check_connection():
        stats = get_database_stats()
        if stats:
            print(f"DB Stats: {stats['users']} users, {stats['teachers']} teachers")

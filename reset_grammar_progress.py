"""
Run this script ONCE on your server to clear all grammar progress
(sessions, XP, weekly spark, errors) so the new system starts fresh.

Usage:  python3 reset_grammar_progress.py
"""

import sys
sys.path.insert(0, '.')

try:
    from database import users_collection
    result = users_collection.update_many({}, {
        '$set': {
            'grammar_xp':           0,
            'grammar_stars':        0,
            'grammar_sessions':     [],
            'grammar_topic_errors': {},
            'grammar_spark':        {},   # clears weekly spark history too
        }
    })
    print(f"✅ Reset grammar progress for {result.modified_count} user(s).")
    print("All grammar XP, stars, sessions, errors, and weekly spark cleared.")
except Exception as e:
    print(f"❌ Error: {e}")
    print("Make sure you run this from the project root directory.")

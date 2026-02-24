# Grammar Galaxy — Update Notes

## Changes Made

### 🗑️ Files REMOVED (old grammar activities — no longer needed)
- `templates/grammar_fill_blanks.html`
- `templates/grammar_sentence_builder.html`
- `templates/grammar_error_spotter.html`
- `templates/grammar_story_fix.html`
- `templates/grammar_word_order.html`
- `templates/grammar_punctuation.html`

### ✅ Files UPDATED
- `templates/grammar_hub.html` — Fixed dashboard layout:
  - Stars & XP now always at **top right**
  - Back to Modules / Grammar Leaderboard / My Grammar Journal buttons are **equally spaced** (flex:1)
  - Quest map updated: **40 XP per node to unlock next** (was cumulative large numbers)
  - Node popup now shows a **"Start Activities!"** play button that navigates to node page
- `app.py` — Old grammar activity routes replaced with new `/grammar/node/<node_id>` system
  - Added `GRAMMAR_NODE_UNLOCK` dict and `NODE_TEMPLATES` dict
  - Added `/grammar/reset-my-progress` endpoint (lets logged-in user reset their own progress)
  - Updated admin reset to also clear `grammar_journal`

### 🆕 Files ADDED (12 node pages)
Each node page has **3 unique activities** + **Boss Level**:

| Node | Activity 1 | Activity 2 | Activity 3 |
|------|-----------|-----------|-----------|
| Nouns | 🎯 Noun Catcher (bubble pop) | ✏️ Fill in the Blank | ❓ Noun MCQ |
| Pronouns | 🎯 Pronoun Pop! | ✏️ Fill in Blank | ❓ Pronoun MCQ |
| Verbs | 🚂 Sentence Train | 🕵️ Error Spotter | ❓ Verb MCQ |
| Adjectives | 🎯 Adj Bubble Pop | 🔠 Word Match | ❓ Adjective MCQ |
| Articles | ✏️ Fill in Blank | ❓ Article MCQ | 🎯 Article Pop! |
| Prepositions | ✏️ Fill in Blank | 🎯 Prep Pop! | ❓ Prep MCQ |
| Conjunctions | 🔗 Join Sentences | 🎯 Conj Pop! | ❓ Conj MCQ |
| Present Tense | ✏️ Fill in Blank | 🎯 Tense Bubble Pop | ❓ Tense MCQ |
| Past Tense | ⏪ Verb Transformer | ✏️ Fill in Blank | ❓ Past Tense MCQ |
| Future Tense | ✏️ Fill in Blank | 🎯 Future Pop! | ❓ Future MCQ |
| Subject-Verb Agr. | 🕵️ Error Spotter | ✏️ Fill in Blank | ❓ Agreement MCQ |
| Punctuation | 🎯 Punctuation Pop! | 🕵️ Error Spotter | ✏️ Fill in Blank |

### XP System
- Each activity: **10 questions × 1 XP = 10 XP max**
- Boss Level: **10 questions × 2 XP = 20 XP max**
- **Total per node: 50 XP max** (30 from activities + 20 from boss)
- Boss Level unlocks only after completing all 3 activities
- Next node unlocks when you have ≥ 40 XP total grammar_xp from previous node

### Unlock Thresholds (grammar_xp needed)
- Nouns: 0 (always unlocked)
- Pronouns: 40
- Verbs: 80
- Adjectives: 120
- Articles: 160
- Prepositions: 200
- Conjunctions: 240
- Present Tense: 280
- Past Tense: 320
- Future Tense: 360
- Subject-Verb Agreement: 400
- Punctuation: 440

## 🚀 To Deploy

1. **Reset all grammar data** (one-time):
   ```
   python3 reset_grammar_progress.py
   ```

2. **Replace your project files** with this updated version.

3. The new grammar routes are:
   - `/grammar` → Hub with quest map
   - `/grammar/node/nouns` → Nouns activities
   - `/grammar/node/pronouns` → etc.
   - `/grammar/reset-my-progress` (POST) → Reset logged-in user's grammar data

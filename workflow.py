import os
import json
import sqlite3
import hashlib
from datetime import datetime
from groq import Groq

# ── Config ──────────────────────────────────────────────────────────────
MODEL_NAME = "openai/gpt-oss-120b"
DB_PATH = "keycoach.db"

# ── Lessons ─────────────────────────────────────────────────────────────
LESSONS = [
    {
        "id": 1,
        "title": "Home Row Basics",
        "difficulty": "Beginner",
        "description": "Get comfortable with the home row keys.",
        "text": "asdf jkl; asdf jkl; fdsa ;lkj",
    },
    {
        "id": 2,
        "title": "Common English Words",
        "difficulty": "Beginner",
        "description": "Practice the most common English words.",
        "text": "the and for that with have this from they will",
    },
    {
        "id": 3,
        "title": "Python Starter",
        "difficulty": "Intermediate",
        "description": "Type your first Python line.",
        "text": 'print("Hello, World!")',
    },
    {
        "id": 4,
        "title": "Numbers & Symbols",
        "difficulty": "Intermediate",
        "description": "Practice numbers and common symbols.",
        "text": "123 456 789 0 !@# $%^ &*() -_=+",
    },
    {
        "id": 5,
        "title": "Motivational Quote",
        "difficulty": "Advanced",
        "description": "A full sentence with mixed characters.",
        "text": "The quick brown fox jumps over the lazy dog.",
    },
    {
        "id": 6,
        "title": "Code Snippet",
        "difficulty": "Advanced",
        "description": "Type a real Python function.",
        "text": "def greet(name): return f'Hello, {name}!'",
    },
]


# ═══════════════════════════════════════════════════════════════════════
#  DATABASE (users + attempts)
# ═══════════════════════════════════════════════════════════════════════
def _conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = _conn()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            lesson_id INTEGER NOT NULL,
            lesson_title TEXT NOT NULL,
            wpm REAL NOT NULL,
            accuracy REAL NOT NULL,
            elapsed REAL NOT NULL,
            typed_text TEXT NOT NULL,
            target_text TEXT NOT NULL,
            keystroke_analysis TEXT,
            feedback TEXT,
            created_at TEXT NOT NULL
        );
        """
    )
    conn.commit()
    conn.close()


def _hash_pw(pw: str) -> str:
    salt = os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 100_000)
    return f"{salt.hex()}${h.hex()}"


def _verify_pw(pw: str, stored: str) -> bool:
    try:
        salt_hex, h_hex = stored.split("$")
        h = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt_hex), 100_000)
        return h.hex() == h_hex
    except Exception:
        return False


def create_user(username: str, password: str):
    username = username.strip()
    if len(username) < 2:
        return False, "Username must be at least 2 characters."
    if len(password) < 4:
        return False, "Password must be at least 4 characters."
    conn = _conn()
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash, created_at) VALUES (?,?,?)",
            (username, _hash_pw(password), datetime.utcnow().isoformat()),
        )
        conn.commit()
        return True, "Account created. You can sign in now."
    except sqlite3.IntegrityError:
        return False, "That username is already taken."
    finally:
        conn.close()


def authenticate(username: str, password: str):
    conn = _conn()
    try:
        row = conn.execute(
            "SELECT id, username, password_hash FROM users WHERE username=?",
            (username.strip(),),
        ).fetchone()
        if row and _verify_pw(password, row["password_hash"]):
            return dict(row)
        return None
    finally:
        conn.close()


def save_attempt(user_id, lesson, typed, target, metrics, keystroke_analysis, feedback):
    conn = _conn()
    try:
        conn.execute(
            """
            INSERT INTO attempts
            (user_id, lesson_id, lesson_title, wpm, accuracy, elapsed,
             typed_text, target_text, keystroke_analysis, feedback, created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                user_id,
                lesson["id"],
                lesson["title"],
                metrics["wpm"],
                metrics["accuracy"],
                metrics["elapsed"],
                typed,
                target,
                json.dumps(keystroke_analysis),
                feedback,
                datetime.utcnow().isoformat(),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_user_stats(user_id):
    conn = _conn()
    try:
        row = conn.execute(
            """
            SELECT COUNT(*) AS total,
                   COALESCE(MAX(wpm),0) AS best_wpm,
                   COALESCE(AVG(accuracy),0) AS avg_acc,
                   COUNT(DISTINCT lesson_id) AS lessons_done
            FROM attempts WHERE user_id=?
            """,
            (user_id,),
        ).fetchone()
        return {
            "total_attempts": row["total"],
            "best_wpm": round(row["best_wpm"], 1),
            "avg_accuracy": round(row["avg_acc"], 1),
            "lessons_done": row["lessons_done"],
        }
    finally:
        conn.close()


def get_recent_attempts(user_id, limit=8):
    conn = _conn()
    try:
        rows = conn.execute(
            """
            SELECT lesson_title, wpm, accuracy, elapsed, created_at
            FROM attempts WHERE user_id=? ORDER BY id DESC LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_weak_keys_history(user_id, limit_attempts=10):
    """Aggregate slow keys across the user's recent attempts."""
    conn = _conn()
    try:
        rows = conn.execute(
            """
            SELECT keystroke_analysis FROM attempts
            WHERE user_id=? ORDER BY id DESC LIMIT ?
            """,
            (user_id, limit_attempts),
        ).fetchall()
    finally:
        conn.close()

    agg = {}
    for r in rows:
        try:
            data = json.loads(r["keystroke_analysis"] or "{}")
        except Exception:
            continue
        for item in data.get("slow_keys", []):
            k = item["key"]
            agg.setdefault(k, {"count": 0, "total_ms": 0})
            agg[k]["count"] += 1
            agg[k]["total_ms"] += item["avg_ms"]
    result = [
        {"key": k, "avg_ms": round(v["total_ms"] / v["count"]), "count": v["count"]}
        for k, v in agg.items()
    ]
    result.sort(key=lambda x: -x["avg_ms"])
    return result[:5]


# ═══════════════════════════════════════════════════════════════════════
#  SESSION STATE
# ═══════════════════════════════════════════════════════════════════════
def init_session_state(st):
    defaults = {
        "logged_in": False,
        "user_id": None,
        "username": "",
        "groq_api_key": "",
        "current_page": "login",
        "current_lesson_idx": 0,
        "lesson_start_time": None,
        "typed_text": "",
        "result": None,
        "completed_lessons": [],
        "pending_submit": False,
        "_reset_typed": False,
        "_kc_reset_counter": 0,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


# ═══════════════════════════════════════════════════════════════════════
#  NAVIGATION
# ═══════════════════════════════════════════════════════════════════════
def start_lesson(st, idx):
    st.session_state.current_lesson_idx = idx
    st.session_state.typed_text = ""
    st.session_state.lesson_start_time = None
    st.session_state.result = None
    st.session_state.pending_submit = False
    st.session_state.current_page = "typing"
    st.session_state._kc_reset_counter += 1
    st.rerun()


def go_to_dashboard(st):
    st.session_state.pending_submit = False
    st.session_state.current_page = "dashboard"
    st.rerun()


def logout(st):
    st.session_state.logged_in = False
    st.session_state.user_id = None
    st.session_state.username = ""
    st.session_state.groq_api_key = ""
    st.session_state.current_page = "login"
    st.session_state.completed_lessons = []
    st.session_state.typed_text = ""
    st.session_state.lesson_start_time = None
    st.session_state.result = None
    st.session_state.current_lesson_idx = 0
    st.session_state.pending_submit = False
    st.rerun()


# ═══════════════════════════════════════════════════════════════════════
#  METRICS
# ═══════════════════════════════════════════════════════════════════════
def calculate_metrics(target, typed, elapsed):
    total = len(typed)
    correct = sum(1 for a, b in zip(target, typed) if a == b)
    accuracy = (correct / total * 100) if total else 0.0
    minutes = elapsed / 60 if elapsed > 0 else 1 / 60
    wpm = (correct / 5) / minutes
    return {
        "wpm": round(wpm, 1),
        "accuracy": round(accuracy, 1),
        "elapsed": round(elapsed, 1),
        "correct_chars": correct,
        "total_chars": total,
        "target_len": len(target),
    }


# ═══════════════════════════════════════════════════════════════════════
#  KEYSTROKE PATTERN ANALYSIS
# ═══════════════════════════════════════════════════════════════════════
def analyze_keystrokes(keystrokes, typed_text):
    """Analyze live keystroke telemetry captured from the browser."""
    empty = {
        "has_data": False,
        "total_keystrokes": 0,
        "backspaces": 0,
        "avg_ikg_ms": 0,
        "burstiness_ms": 0,
        "slow_keys": [],
        "fast_keys": [],
        "correction_ratio": 0.0,
        "hesitations": [],
    }
    if not keystrokes:
        return empty

    backspaces = 0
    printable = []
    for k in keystrokes:
        key = k.get("key", "")
        if key == "Backspace":
            backspaces += 1
        elif len(key) == 1:
            printable.append(k)

    gaps = []
    for i in range(1, len(printable)):
        gap = printable[i]["t"] - printable[i - 1]["t"]
        # Ignore multi-second idle pauses
        if 0 < gap < 5000:
            gaps.append((gap, printable[i]["key"]))

    avg_ikg = sum(g for g, _ in gaps) / len(gaps) if gaps else 0
    if gaps and avg_ikg > 0:
        var = sum((g - avg_ikg) ** 2 for g, _ in gaps) / len(gaps)
        burst = var ** 0.5
    else:
        burst = 0

    by_key = {}
    for gap, key in gaps:
        by_key.setdefault(key, []).append(gap)
    key_stats = [
        {"key": k, "avg_ms": round(sum(v) / len(v)), "count": len(v)}
        for k, v in by_key.items()
    ]
    slow_keys = sorted(key_stats, key=lambda x: -x["avg_ms"])[:5]
    fast_keys = sorted(key_stats, key=lambda x: x["avg_ms"])[:5]

    threshold = max(avg_ikg * 1.5, 300)
    hesitations = [
        {"key": key, "ms": round(gap)}
        for gap, key in gaps
        if gap > threshold
    ]
    hesitations.sort(key=lambda x: -x["ms"])
    hesitations = hesitations[:5]

    return {
        "has_data": True,
        "total_keystrokes": len(keystrokes),
        "backspaces": backspaces,
        "avg_ikg_ms": round(avg_ikg),
        "burstiness_ms": round(burst),
        "slow_keys": slow_keys,
        "fast_keys": fast_keys,
        "correction_ratio": round(backspaces / max(len(typed_text), 1), 2),
        "hesitations": hesitations,
    }


# ═══════════════════════════════════════════════════════════════════════
#  AI FEEDBACK (pattern-aware, uses user-provided API key)
# ═══════════════════════════════════════════════════════════════════════
def get_ai_feedback(lesson, target, typed, metrics, pattern, weak_history, api_key):
    if not api_key or not api_key.strip():
        return (
            "⚠️ No Groq API key provided. Please sign out and enter your "
            "Groq API key on the login screen to enable AI feedback."
        )

    mismatches = []
    for i, (a, b) in enumerate(zip(target, typed)):
        if a != b:
            mismatches.append(f"pos {i}: '{a}'→'{b}'")
    mismatch_str = "; ".join(mismatches[:10]) if mismatches else "None (perfect match)"

    if pattern.get("has_data"):
        slow_str = (
            ", ".join(f"'{k['key']}' ({k['avg_ms']}ms)" for k in pattern["slow_keys"])
            or "N/A"
        )
        fast_str = (
            ", ".join(f"'{k['key']}' ({k['avg_ms']}ms)" for k in pattern["fast_keys"])
            or "N/A"
        )
        hes_str = (
            ", ".join(f"'{h['key']}' (paused {h['ms']}ms)" for h in pattern["hesitations"])
            or "None"
        )
        pattern_block = (
            f"TYPING PATTERN TELEMETRY (live keystroke capture):\n"
            f"- Total keystrokes: {pattern['total_keystrokes']}\n"
            f"- Backspaces: {pattern['backspaces']} "
            f"(correction ratio: {pattern['correction_ratio']})\n"
            f"- Average inter-key gap: {pattern['avg_ikg_ms']}ms\n"
            f"- Rhythm variance / burstiness: {pattern['burstiness_ms']}ms "
            f"(higher = less consistent)\n"
            f"- Slowest keys: {slow_str}\n"
            f"- Fastest keys: {fast_str}\n"
            f"- Notable hesitations: {hes_str}\n"
        )
    else:
        pattern_block = (
            "TYPING PATTERN TELEMETRY: Not available this session "
            "(feedback must rely on final metrics only).\n"
        )

    if weak_history:
        hist_str = ", ".join(
            f"'{w['key']}' ({w['avg_ms']}ms avg over {w['count']} attempts)"
            for w in weak_history
        )
        pattern_block += f"\nHISTORICAL WEAK KEYS (across past sessions): {hist_str}\n"

    prompt = f"""You are KeyCoach AI, an expert typing coach.

A student finished a lesson. Give SHORT, SPECIFIC feedback referencing the
ACTUAL typing pattern telemetry — not generic advice.

LESSON: {lesson['title']} ({lesson['difficulty']})
TARGET: "{target}"
TYPED:  "{typed}"

FINAL METRICS:
- WPM: {metrics['wpm']}
- Accuracy: {metrics['accuracy']}%
- Time: {metrics['elapsed']}s
- Correct characters: {metrics['correct_chars']}/{metrics['total_chars']}
- Mismatches: {mismatch_str}

{pattern_block}

Rules:
- If telemetry exists, reference at least TWO concrete patterns (e.g. a slow key,
  a hesitation, burstiness, or frequent backspaces). Explain what it likely
  means about their technique.
- If historical weak keys exist, mention how this session compares.
- Never invent data you weren't given.
- Structure your answer EXACTLY as:

**Overall**: one sentence.

**Pattern insights**:
- bullet 1
- bullet 2
- bullet 3

**What to practice next**:
- bullet 1
- bullet 2

Keep under 150 words. Encouraging tone. Use markdown."""

    try:
        client = Groq(api_key=api_key.strip())
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": "You are a concise, data-driven typing coach."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
            max_tokens=400,
        )
        return resp.choices[0].message.content
    except Exception as e:
        return (
            f"⚠️ AI feedback unavailable right now (`{e}`). "
            f"Quick summary — WPM: {metrics['wpm']}, Accuracy: {metrics['accuracy']}%. "
            "Check that your Groq API key is valid."
        )

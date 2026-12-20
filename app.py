import json
import time
import html
import streamlit as st
from streamlit_js_eval import streamlit_js_eval

from workflow import (
    LESSONS, init_db, init_session_state,
    create_user, authenticate,
    save_attempt, get_user_stats, get_recent_attempts, get_weak_keys_history,
    start_lesson, go_to_dashboard, logout,
    calculate_metrics, analyze_keystrokes, get_ai_feedback,
)

# ── Page Config ─────────────────────────────────────────────────────────
st.set_page_config(page_title="KeyCoach AI", page_icon="⌨️",
                   layout="wide", initial_sidebar_state="collapsed")

# ── CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    #MainMenu {visibility: hidden;} footer {visibility: hidden;}
    .stApp { background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%); }

    .brand {
        font-weight: 800;
        background: linear-gradient(90deg, #667eea, #764ba2);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem !important; font-size: 2.1rem;
    }
    .subtitle { color: #64748b; font-size: 1.02rem; margin-top: 0; }

    .target-text {
        font-family: 'Courier New', monospace;
        font-size: 1.28rem; line-height: 1.9;
        background: #ffffff; padding: 1.4rem;
        border-radius: 12px; border: 2px dashed #cbd5e1;
        color: #0f172a; letter-spacing: 0.02em;
        margin-bottom: 1rem; word-wrap: break-word;
    }
    .badge {
        background: #eef2ff; color: #4f46e5; padding: 0.2rem 0.7rem;
        border-radius: 999px; font-size: 0.75rem; font-weight: 600;
        vertical-align: middle; margin-left: 0.5rem;
    }
    div[data-testid="stMetricValue"] {
        font-size: 1.6rem; font-weight: 700; color: #4f46e5;
    }
    .stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #667eea, #764ba2);
        border: none; font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

# ── Init ────────────────────────────────────────────────────────────────
init_db()
init_session_state(st)

# Install keystroke listener once per browser session
if not st.session_state._kc_listener_installed:
    streamlit_js_eval(js_expressions="""
    (() => {
        if (!window.__kc_listener_installed) {
            window.__kc_listener_installed = true;
            window.__kc_keystrokes = window.__kc_keystrokes || [];
            window.__kc_input_start = window.__kc_input_start || null;
            document.addEventListener('keydown', (e) => {
                const t = e.target;
                if (!t || t.tagName !== 'TEXTAREA') return;
                if (window.__kc_input_start === null) {
                    window.__kc_input_start = Date.now();
                }
                window.__kc_keystrokes.push({
                    t: Date.now() - window.__kc_input_start,
                    key: e.key,
                    shift: e.shiftKey
                });
            }, true);
        }
        return 'ok';
    })()
    """, key="install_kc_listener")
    st.session_state._kc_listener_installed = True


# ═══════════════════════════════════════════════════════════════════════
#  PAGES
# ═══════════════════════════════════════════════════════════════════════
def login_page():
    st.markdown('<div style="height:5vh;"></div>', unsafe_allow_html=True)
    _, col, _ = st.columns([1, 1.5, 1])
    with col:
        with st.container(border=True):
            st.markdown(
                '<h1 style="text-align:center;font-size:2.2rem;font-weight:800;'
                'background:linear-gradient(90deg,#667eea,#764ba2);'
                '-webkit-background-clip:text;-webkit-text-fill-color:transparent;">'
                "⌨️ KeyCoach AI</h1>",
                unsafe_allow_html=True,
            )
            st.markdown(
                '<p style="text-align:center;color:#64748b;">'
                "Type faster. Type smarter. Powered by AI.</p>",
                unsafe_allow_html=True,
            )

            tab_login, tab_signup = st.tabs(["🔐 Sign In", "✨ Create Account"])

            with tab_login:
                u = st.text_input("Username", key="login_user")
                p = st.text_input("Password", type="password", key="login_pw")
                if st.button("Sign In", use_container_width=True, type="primary",
                             key="btn_login"):
                    user = authenticate(u, p)
                    if user:
                        st.session_state.logged_in = True
                        st.session_state.user_id = user["id"]
                        st.session_state.username = user["username"]
                        st.session_state.current_page = "dashboard"
                        st.session_state._need_kc_reset = True
                        st.rerun()
                    else:
                        st.error("Invalid username or password.")

            with tab_signup:
                nu = st.text_input("Choose a username", key="signup_user")
                np = st.text_input("Choose a password", type="password", key="signup_pw")
                np2 = st.text_input("Confirm password", type="password", key="signup_pw2")
                if st.button("Create Account", use_container_width=True, key="btn_signup"):
                    if np != np2:
                        st.error("Passwords do not match.")
                    else:
                        ok, msg = create_user(nu, np)
                        (st.success if ok else st.error)(msg)


def dashboard_page():
    header, logout_col = st.columns([5, 1])
    with header:
        st.markdown(
            f'<h1 class="brand">Welcome, {html.escape(st.session_state.username)} 👋</h1>',
            unsafe_allow_html=True,
        )
        st.markdown('<p class="subtitle">Pick a lesson and start typing</p>',
                    unsafe_allow_html=True)
    with logout_col:
        st.write("")
        if st.button("Logout", use_container_width=True):
            logout(st)

    stats = get_user_stats(st.session_state.user_id)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        with st.container(border=True):
            st.metric("Lessons Done", f"{stats['lessons_done']} / {len(LESSONS)}")
    with c2:
        with st.container(border=True):
            st.metric("Best WPM", stats["best_wpm"])
    with c3:
        with st.container(border=True):
            st.metric("Avg Accuracy", f"{stats['avg_accuracy']}%")
    with c4:
        with st.container(border=True):
            st.metric("Total Attempts", stats["total_attempts"])

    st.write("")

    # Weak keys panel
    weak = get_weak_keys_history(st.session_state.user_id)
    if weak:
        with st.container(border=True):
            st.markdown("### 🎯 Your Slowest Keys (across recent sessions)")
            cols = st.columns(len(weak))
            for i, w in enumerate(weak):
                with cols[i]:
                    st.metric(
                        f"'{w['key']}'",
                        f"{w['avg_ms']}ms",
                        help=f"Average keystroke latency over {w['count']} attempt(s)",
                    )

    st.write("")
    st.markdown("### 📚 Lessons")
    cols = st.columns(3)
    for idx, lesson in enumerate(LESSONS):
        with cols[idx % 3]:
            with st.container(border=True):
                st.markdown(f"#### {lesson['title']}")
                st.caption(lesson["difficulty"])
                st.write(lesson["description"])
                if st.button("Start Lesson", key=f"start_{idx}",
                             use_container_width=True, type="primary"):
                    start_lesson(st, idx)

    # Recent attempts
    recent = get_recent_attempts(st.session_state.user_id, limit=5)
    if recent:
        st.write("")
        st.markdown("### 📈 Recent Attempts")
        for r in recent:
            with st.container(border=True):
                col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
                col1.write(f"**{r['lesson_title']}**")
                col2.write(f"⚡ {r['wpm']} WPM")
                col3.write(f"🎯 {r['accuracy']}%")
                col4.write(f"⏱️ {r['elapsed']}s")


def _clear_typing():
    st.session_state._reset_typed = True


def _on_typed_change():
    if st.session_state.lesson_start_time is None and st.session_state.typed_text:
        st.session_state.lesson_start_time = time.time()


def typing_page():
    if st.session_state.get("_reset_typed"):
        st.session_state.typed_text = ""
        st.session_state.lesson_start_time = None
        st.session_state._reset_typed = False

    # Reset keystroke buffer when a new lesson starts
    if st.session_state.get("_need_kc_reset", False):
        st.session_state._kc_reset_counter += 1
        streamlit_js_eval(js_expressions="""
        (() => {
            window.__kc_keystrokes = [];
            window.__kc_input_start = null;
            return 'reset';
        })()
        """, key=f"kc_reset_{st.session_state._kc_reset_counter}")
        st.session_state._need_kc_reset = False

    idx = st.session_state.current_lesson_idx
    lesson = LESSONS[idx]

    if st.button("← Back to Dashboard"):
        go_to_dashboard(st)

    st.markdown(
        f"### 📝 {html.escape(lesson['title'])} "
        f"<span class='badge'>{lesson['difficulty']}</span>",
        unsafe_allow_html=True,
    )
    st.caption(f"Lesson {idx + 1} of {len(LESSONS)} · {lesson['description']}")

    st.markdown(
        f'<div class="target-text">{html.escape(lesson["text"])}</div>',
        unsafe_allow_html=True,
    )

    st.text_area(
        "Type the text above:",
        key="typed_text",
        height=130,
        on_change=_on_typed_change,
        placeholder="Start typing here...",
    )

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Submit ✅", type="primary", use_container_width=True):
            typed = st.session_state.typed_text
            if not typed.strip():
                st.error("Please type something first.")
            else:
                # ── Fetch live keystroke data ──────────────────────────
                st.session_state._kc_fetch_counter += 1
                data_json = streamlit_js_eval(
                    js_expressions=(
                        "JSON.stringify({keystrokes: window.__kc_keystrokes||[], "
                        "start: window.__kc_input_start})"
                    ),
                    key=f"kc_fetch_{st.session_state._kc_fetch_counter}",
                )
                keystrokes = []
                try:
                    if data_json:
                        keystrokes = json.loads(data_json).get("keystrokes", [])
                except Exception:
                    keystrokes = []

                # ── Metrics ────────────────────────────────────────────
                start_t = st.session_state.lesson_start_time or time.time()
                elapsed = max(time.time() - start_t, 0.1)
                metrics = calculate_metrics(lesson["text"], typed, elapsed)

                # ── Pattern analysis ──────────────────────────────────
                pattern = analyze_keystrokes(keystrokes, typed)
                weak_hist = get_weak_keys_history(st.session_state.user_id)

                with st.spinner("🤖 AI Coach is analyzing your typing patterns..."):
                    feedback = get_ai_feedback(
                        lesson, lesson["text"], typed,
                        metrics, pattern, weak_hist,
                    )

                # ── Persist ────────────────────────────────────────────
                save_attempt(
                    st.session_state.user_id, lesson, typed, lesson["text"],
                    metrics, pattern, feedback,
                )

                st.session_state.result = {
                    "lesson": lesson,
                    "typed": typed,
                    "metrics": metrics,
                    "pattern": pattern,
                    "feedback": feedback,
                }
                st.session_state.current_page = "result"
                st.rerun()
    with col2:
        st.button("Clear", use_container_width=True, on_click=_clear_typing)


def result_page():
    result = st.session_state.result
    if not result:
        go_to_dashboard(st)
        return

    lesson = result["lesson"]
    metrics = result["metrics"]
    pattern = result["pattern"]

    if metrics["accuracy"] >= 100:
        st.balloons()

    st.markdown('<h1 class="brand">🎉 Lesson Complete!</h1>', unsafe_allow_html=True)
    st.markdown(
        f'<p class="subtitle">{html.escape(lesson["title"])} · {lesson["difficulty"]}</p>',
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1: st.metric("⚡ WPM", metrics["wpm"])
    with c2: st.metric("🎯 Accuracy", f"{metrics['accuracy']}%")
    with c3: st.metric("⏱️ Time", f"{metrics['elapsed']}s")
    with c4: st.metric("✅ Correct", f"{metrics['correct_chars']}/{metrics['total_chars']}")

    # Pattern summary
    if pattern.get("has_data"):
        st.write("")
        st.markdown("### 🔬 Typing Pattern Snapshot")
        p1, p2, p3, p4 = st.columns(4)
        with p1:
            with st.container(border=True):
                st.metric("Avg key gap", f"{pattern['avg_ikg_ms']}ms")
        with p2:
            with st.container(border=True):
                st.metric("Rhythm variance", f"{pattern['burstiness_ms']}ms")
        with p3:
            with st.container(border=True):
                st.metric("Backspaces", pattern["backspaces"])
        with p4:
            with st.container(border=True):
                slow_key = pattern["slow_keys"][0]["key"] if pattern["slow_keys"] else "—"
                slow_ms = pattern["slow_keys"][0]["avg_ms"] if pattern["slow_keys"] else 0
                st.metric("Slowest key", f"'{slow_key}'" if slow_key != "—" else "—",
                          f"{slow_ms}ms" if slow_ms else None)

    st.write("")
    st.markdown("### 🤖 AI Coach Feedback")
    with st.container(border=True):
        st.markdown(result["feedback"])

    st.write("")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔁 Try Again", use_container_width=True):
            start_lesson(st, st.session_state.current_lesson_idx)
    with col2:
        next_idx = st.session_state.current_lesson_idx + 1
        if next_idx < len(LESSONS):
            if st.button("➡️ Next Lesson", type="primary", use_container_width=True):
                start_lesson(st, next_idx)
        else:
            if st.button("🏠 Back to Dashboard", type="primary", use_container_width=True):
                go_to_dashboard(st)


# ═══════════════════════════════════════════════════════════════════════
#  ROUTER
# ═══════════════════════════════════════════════════════════════════════
def main():
    page = st.session_state.current_page
    if not st.session_state.logged_in and page != "login":
        st.session_state.current_page = "login"
        page = "login"

    if page == "login":       login_page()
    elif page == "dashboard": dashboard_page()
    elif page == "typing":    typing_page()
    elif page == "result":    result_page()
    else:                     login_page()


main()
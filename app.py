import json
import html
import streamlit as st
from streamlit_js_eval import streamlit_js_eval

from workflow import (
    LESSONS,
    init_db,
    init_session_state,
    create_user,
    authenticate,
    save_attempt,
    get_user_stats,
    get_recent_attempts,
    get_weak_keys_history,
    start_lesson,
    go_to_dashboard,
    logout,
    calculate_metrics,
    analyze_keystrokes,
    get_ai_feedback,
)

# ── Page Config ─────────────────────────────────────────────────────────
st.set_page_config(
    page_title="KeyCoach AI",
    page_icon="⌨️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Custom CSS ──────────────────────────────────────────────────────────
st.markdown(
    """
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

    /* Live stats bar */
    .kc-live-stats {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 12px;
        margin-bottom: 10px;
    }
    .kc-stat-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 12px 16px;
        display: flex;
        flex-direction: column;
        box-shadow: 0 1px 2px rgba(15,23,42,0.04);
    }
    .kc-stat-label {
        font-size: 0.78rem;
        color: #64748b;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    .kc-stat-val {
        font-size: 1.55rem;
        font-weight: 800;
        color: #4f46e5;
    }

    .kc-progress-track {
        width: 100%;
        height: 8px;
        background: #e2e8f0;
        border-radius: 999px;
        overflow: hidden;
        margin-bottom: 14px;
    }
    .kc-progress-fill {
        height: 100%;
        width: 0%;
        background: #6366f1;
        border-radius: 999px;
        transition: width 0.15s ease, background 0.15s ease;
    }

    /* Target text with live coloring */
    .target-text {
        font-family: 'Courier New', monospace;
        font-size: 1.32rem;
        line-height: 2.0;
        background: #ffffff;
        padding: 1.4rem;
        border-radius: 12px;
        border: 2px dashed #cbd5e1;
        color: #475569;
        letter-spacing: 0.02em;
        margin-bottom: 1rem;
        word-wrap: break-word;
    }
    .kc-char {
        padding: 1px 2px;
        border-radius: 4px;
        transition: background-color 0.08s ease, color 0.08s ease;
    }
    .kc-correct {
        color: #15803d !important;
        background-color: #dcfce7;
        font-weight: 700;
    }
    .kc-wrong {
        color: #dc2626 !important;
        background-color: #fee2e2;
        text-decoration: underline wavy #dc2626;
        font-weight: 700;
    }
    .kc-extra {
        color: #dc2626 !important;
        background-color: #fecaca;
        font-weight: 700;
    }
    .kc-current {
        background-color: #e0e7ff;
        border-bottom: 3px solid #6366f1;
        color: #312e81 !important;
        font-weight: 700;
    }
    .kc-pending {
        color: #475569;
    }

    /* Textarea styling */
    div[data-testid="stTextArea"] textarea {
        font-family: 'Courier New', monospace;
        font-size: 1.15rem;
        line-height: 1.7;
        background: #ffffff;
        border: 2px solid #cbd5e1;
        border-radius: 12px;
    }
    div[data-testid="stTextArea"] textarea:focus {
        border-color: #667eea;
        box-shadow: 0 0 0 3px rgba(102,126,234,0.15);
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
""",
    unsafe_allow_html=True,
)

# ── Init ────────────────────────────────────────────────────────────────
init_db()
init_session_state(st)


# ═══════════════════════════════════════════════════════════════════════
#  LOGIN PAGE (with Groq API key input)
# ═══════════════════════════════════════════════════════════════════════
def login_page():
    st.markdown('<div style="height:4vh;"></div>', unsafe_allow_html=True)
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

            st.markdown("##### 🔑 Groq API Key")
            groq_key = st.text_input(
                "Groq API Key",
                type="password",
                placeholder="gsk_...",
                key="login_groq_key",
                label_visibility="collapsed",
                help="Your key is used only in this session and never stored on disk.",
            )
            st.caption(
                "Required for AI feedback. Get a free key at "
                "[console.groq.com/keys](https://console.groq.com/keys)"
            )

            tab_login, tab_signup = st.tabs(["🔐 Sign In", "✨ Create Account"])

            with tab_login:
                u = st.text_input("Username", key="login_user")
                p = st.text_input("Password", type="password", key="login_pw")
                if st.button("Sign In", use_container_width=True, type="primary", key="btn_login"):
                    if not groq_key.strip().startswith("gsk_"):
                        st.error("Please enter a valid Groq API key (starts with `gsk_`).")
                    elif not u.strip() or not p:
                        st.error("Please enter your username and password.")
                    else:
                        user = authenticate(u, p)
                        if user:
                            st.session_state.logged_in = True
                            st.session_state.user_id = user["id"]
                            st.session_state.username = user["username"]
                            st.session_state.groq_api_key = groq_key.strip()
                            st.session_state.current_page = "dashboard"
                            st.rerun()
                        else:
                            st.error("Invalid username or password.")

            with tab_signup:
                nu = st.text_input("Choose a username", key="signup_user")
                np = st.text_input("Choose a password", type="password", key="signup_pw")
                np2 = st.text_input("Confirm password", type="password", key="signup_pw2")
                if st.button("Create Account", use_container_width=True, key="btn_signup"):
                    if not groq_key.strip().startswith("gsk_"):
                        st.error("Please enter a valid Groq API key (starts with `gsk_`).")
                    elif np != np2:
                        st.error("Passwords do not match.")
                    else:
                        ok, msg = create_user(nu, np)
                        (st.success if ok else st.error)(msg)


# ═══════════════════════════════════════════════════════════════════════
#  DASHBOARD PAGE
# ═══════════════════════════════════════════════════════════════════════
def dashboard_page():
    header, logout_col = st.columns([5, 1])
    with header:
        st.markdown(
            f'<h1 class="brand">Welcome, {html.escape(st.session_state.username)} 👋</h1>',
            unsafe_allow_html=True,
        )
        st.markdown('<p class="subtitle">Pick a lesson and start typing</p>', unsafe_allow_html=True)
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
                if st.button(
                    "Start Lesson",
                    key=f"start_{idx}",
                    use_container_width=True,
                    type="primary",
                ):
                    start_lesson(st, idx)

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


# ═══════════════════════════════════════════════════════════════════════
#  TYPING PAGE
# ═══════════════════════════════════════════════════════════════════════
def _build_initial_target_html(target: str) -> str:
    parts = []
    for i, ch in enumerate(target):
        safe = "&nbsp;" if ch == " " else html.escape(ch)
        cls = "kc-current" if i == 0 else "kc-pending"
        parts.append(f'<span class="kc-char {cls}">{safe}</span>')
    return "".join(parts)


def _get_setup_js(target: str) -> str:
    js_template = r"""
    (() => {
        const win = window.parent;
        const doc = win.document;
        const target = __TARGET__;

        win.__kc_target_text = target;
        if (win.__kc_reset_flag !== true) {
            win.__kc_keystrokes = win.__kc_keystrokes || [];
        }
        win.__kc_bridge_state = 'init';

        function escHtml(s) {
            return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
        }

        function getLiveStats(typed, elapsedMs) {
            const tgt = win.__kc_target_text || '';
            let correct = 0;
            for (let i = 0; i < typed.length; i++) {
                if (i < tgt.length && typed[i] === tgt[i]) correct++;
            }
            const acc = typed.length > 0 ? Math.round((correct / typed.length) * 100) : 100;
            const elapsedSec = Math.max(elapsedMs / 1000, 0.1);
            const wpm = (typed.length > 0 && elapsedMs > 500)
                ? Math.round((correct / 5) / (elapsedSec / 60))
                : 0;
            return { correct, acc, wpm, elapsedSec };
        }

        function renderLive(ta) {
            const typed = ta.value;
            const tgt = win.__kc_target_text || '';
            const targetEl = doc.getElementById('kc-target-box');

            if (targetEl) {
                let htmlStr = '';
                for (let i = 0; i < tgt.length; i++) {
                    const ch = tgt[i] === ' ' ? '&nbsp;' : escHtml(tgt[i]);
                    if (i < typed.length) {
                        if (typed[i] === tgt[i]) {
                            htmlStr += '<span class="kc-char kc-correct">' + ch + '</span>';
                        } else {
                            htmlStr += '<span class="kc-char kc-wrong">' + ch + '</span>';
                        }
                    } else if (i === typed.length) {
                        htmlStr += '<span class="kc-char kc-current">' + ch + '</span>';
                    } else {
                        htmlStr += '<span class="kc-char kc-pending">' + ch + '</span>';
                    }
                }
                if (typed.length > tgt.length) {
                    for (let i = tgt.length; i < typed.length; i++) {
                        htmlStr += '<span class="kc-char kc-extra">' + escHtml(typed[i]) + '</span>';
                    }
                }
                targetEl.innerHTML = htmlStr;
            }

            const now = Date.now();
            if (win.__kc_input_start === null && typed.length > 0) {
                win.__kc_input_start = now;
            }
            if (typed.length === 0) {
                win.__kc_input_start = null;
                win.__kc_keystrokes = [];
            }

            const elapsedMs = win.__kc_input_start ? (now - win.__kc_input_start) : 0;
            const stats = getLiveStats(typed, elapsedMs);

            const wpmEl = doc.getElementById('kc-live-wpm');
            const accEl = doc.getElementById('kc-live-acc');
            const timeEl = doc.getElementById('kc-live-time');
            const progEl = doc.getElementById('kc-live-progress');
            const barEl = doc.getElementById('kc-progress-fill');

            if (wpmEl) wpmEl.textContent = String(stats.wpm);
            if (accEl) accEl.textContent = stats.acc + '%';
            if (timeEl) timeEl.textContent = stats.elapsedSec.toFixed(1) + 's';
            if (progEl) progEl.textContent = Math.min(typed.length, tgt.length) + ' / ' + tgt.length;
            if (barEl) {
                const pct = tgt.length > 0 ? Math.min((typed.length / tgt.length) * 100, 100) : 0;
                barEl.style.width = pct + '%';
                barEl.style.background = stats.acc >= 95 ? '#16a34a'
                    : (stats.acc >= 80 ? '#d97706' : '#dc2626');
            }

            win.__kc_payload = JSON.stringify({
                typed: typed,
                keystrokes: (win.__kc_keystrokes || []).slice(-2000),
                elapsed_ms: elapsedMs
            });
        }

        win.__kc_render_live = renderLive;

        function bindElements() {
            const ta = doc.querySelector('div[data-testid="stTextArea"] textarea');
            if (ta && !ta.__kcBound) {
                ta.__kcBound = true;
                win.__kc_keystrokes = [];
                win.__kc_input_start = null;

                ta.addEventListener('keydown', (e) => {
                    if (!win.__kc_keystrokes) win.__kc_keystrokes = [];
                    win.__kc_keystrokes.push({
                        t: Date.now(),
                        key: e.key,
                        shift: e.shiftKey
                    });
                });

                ta.addEventListener('input', () => {
                    if (ta.value.length > 0 && win.__kc_input_start === null) {
                        win.__kc_input_start = Date.now();
                    }
                    renderLive(ta);
                });

                if (ta.value) renderLive(ta);
            }

            const buttons = doc.querySelectorAll('div[data-testid="stButton"] button');
            buttons.forEach((btn) => {
                if (!btn.innerText || !btn.innerText.includes('Submit')) return;
                if (!btn.__kcBound) {
                    btn.__kcBound = true;
                    const captureSubmit = () => {
                        const taNow = doc.querySelector('div[data-testid="stTextArea"] textarea');
                        if (taNow) {
                            if (taNow.value.length > 0 && win.__kc_input_start === null) {
                                win.__kc_input_start = Date.now();
                            }
                            renderLive(taNow);
                        }
                        win.__kc_bridge_state = 'SUBMIT_' + Date.now();
                    };
                    btn.addEventListener('mousedown', captureSubmit, true);
                    btn.addEventListener('click', captureSubmit, true);
                }
            });
        }

        bindElements();
        setTimeout(bindElements, 100);
        setTimeout(bindElements, 350);

        if (!win.__kc_timer) {
            win.__kc_timer = setInterval(() => {
                const taNow = doc.querySelector('div[data-testid="stTextArea"] textarea');
                if (taNow && taNow.value.length > 0 && win.__kc_render_live) {
                    win.__kc_render_live(taNow);
                }
            }, 200);
        }

        win.__kc_get_bridge = () => {
            const st = win.__kc_bridge_state || 'init';
            if (st.indexOf('SUBMIT_') === 0) {
                return JSON.stringify({ state: st, payload: win.__kc_payload });
            }
            return JSON.stringify({ state: 'init', payload: null });
        };

        return 'setup_done';
    })()
    """
    return js_template.replace("__TARGET__", json.dumps(target))


def _clear_typing():
    st.session_state._reset_typed = True


def _process_submission(lesson, payload_raw, user_id):
    try:
        payload = json.loads(payload_raw) if isinstance(payload_raw, str) else payload_raw
    except Exception:
        payload = {}

    typed = payload.get("typed", "")
    keystrokes = payload.get("keystrokes", [])
    elapsed_ms = payload.get("elapsed_ms", 0)

    if not typed.strip():
        st.error("Please type something before submitting.")
        return False

    elapsed = max(elapsed_ms / 1000.0, 0.1) if elapsed_ms else 0.1
    metrics = calculate_metrics(lesson["text"], typed, elapsed)
    pattern = analyze_keystrokes(keystrokes, typed)
    weak_hist = get_weak_keys_history(user_id)

    with st.spinner("🤖 AI Coach is analyzing your typing patterns..."):
        feedback = get_ai_feedback(
            lesson,
            lesson["text"],
            typed,
            metrics,
            pattern,
            weak_hist,
            api_key=st.session_state.groq_api_key,
        )

    save_attempt(user_id, lesson, typed, lesson["text"], metrics, pattern, feedback)

    st.session_state.result = {
        "lesson": lesson,
        "typed": typed,
        "metrics": metrics,
        "pattern": pattern,
        "feedback": feedback,
    }
    st.session_state.pending_submit = False
    st.session_state.current_page = "result"
    return True


def typing_page():
    # Handle pending reset from Clear button
    if st.session_state.get("_reset_typed"):
        st.session_state.typed_text = ""
        st.session_state.lesson_start_time = None
        st.session_state._reset_typed = False
        st.session_state._kc_reset_counter += 1

    idx = st.session_state.current_lesson_idx
    if idx >= len(LESSONS):
        idx = 0
        st.session_state.current_lesson_idx = 0
    lesson = LESSONS[idx]
    target = lesson["text"]

    # ── JS -> Python bridge (must be before UI widgets) ────────────────
    kc_bridge_raw = streamlit_js_eval(
        js_expressions=(
            "(window.parent && window.parent.__kc_get_bridge) "
            "? window.parent.__kc_get_bridge() "
            ": '{\"state\":\"init\",\"payload\":null}'"
        ),
        key="kc_bridge",
    )

    bridge_state = "init"
    bridge_payload = None
    if kc_bridge_raw:
        try:
            obj = json.loads(kc_bridge_raw) if isinstance(kc_bridge_raw, str) else kc_bridge_raw
            bridge_state = obj.get("state", "init")
            bridge_payload = obj.get("payload")
        except Exception:
            pass

    # If we have a captured SUBMIT payload, process it now
    if (
        (st.session_state.pending_submit or str(bridge_state).startswith("SUBMIT_"))
        and bridge_payload
    ):
        ok = _process_submission(lesson, bridge_payload, st.session_state.user_id)
        if ok:
            st.rerun()

    # ── Navigation ─────────────────────────────────────────────────────
    if st.button("← Back to Dashboard"):
        go_to_dashboard(st)

    st.markdown(
        f"### 📝 {html.escape(lesson['title'])} "
        f"<span class='badge'>{lesson['difficulty']}</span>",
        unsafe_allow_html=True,
    )
    st.caption(f"Lesson {idx + 1} of {len(LESSONS)} · {lesson['description']}")

    # ── Live Stats Bar ─────────────────────────────────────────────────
    st.markdown(
        f"""
        <div class="kc-live-stats">
            <div class="kc-stat-card">
                <span class="kc-stat-label">⚡ Live WPM</span>
                <span class="kc-stat-val" id="kc-live-wpm">0</span>
            </div>
            <div class="kc-stat-card">
                <span class="kc-stat-label">🎯 Accuracy</span>
                <span class="kc-stat-val" id="kc-live-acc">100%</span>
            </div>
            <div class="kc-stat-card">
                <span class="kc-stat-label">⏱️ Time</span>
                <span class="kc-stat-val" id="kc-live-time">0.0s</span>
            </div>
            <div class="kc-stat-card">
                <span class="kc-stat-label">✅ Progress</span>
                <span class="kc-stat-val" id="kc-live-progress">0 / {len(target)}</span>
            </div>
        </div>
        <div class="kc-progress-track">
            <div class="kc-progress-fill" id="kc-progress-fill"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── Target Text (live green/red) ───────────────────────────────────
    st.markdown(
        f'<div class="target-text" id="kc-target-box">{_build_initial_target_html(target)}</div>',
        unsafe_allow_html=True,
    )

    # ── Typing Input ───────────────────────────────────────────────────
    st.text_area(
        "Type the text above:",
        key="typed_text",
        height=130,
        placeholder="Start typing here...",
    )

    # ── Action Buttons ─────────────────────────────────────────────────
    col1, col2 = st.columns(2)
    with col1:
        submit_clicked = st.button(
            "Submit ✅", type="primary", use_container_width=True, key="btn_submit"
        )
    with col2:
        st.button(
            "Clear", use_container_width=True, key="btn_clear", on_click=_clear_typing
        )

    if submit_clicked:
        if str(bridge_state).startswith("SUBMIT_") and bridge_payload:
            ok = _process_submission(lesson, bridge_payload, st.session_state.user_id)
            if ok:
                st.rerun()
        else:
            st.session_state.pending_submit = True
            st.info("⏳ Capturing your typing data — processing automatically...")

    # ── Setup JS (runs after DOM elements exist) ───────────────────────
    streamlit_js_eval(
        js_expressions=_get_setup_js(target),
        key=f"kc_setup_{idx}_{st.session_state._kc_reset_counter}",
    )


# ═══════════════════════════════════════════════════════════════════════
#  RESULT PAGE
# ═══════════════════════════════════════════════════════════════════════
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
    with c1:
        st.metric("⚡ WPM", metrics["wpm"])
    with c2:
        st.metric("🎯 Accuracy", f"{metrics['accuracy']}%")
    with c3:
        st.metric("⏱️ Time", f"{metrics['elapsed']}s")
    with c4:
        st.metric("✅ Correct", f"{metrics['correct_chars']}/{metrics['total_chars']}")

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
                st.metric(
                    "Slowest key",
                    f"'{slow_key}'" if slow_key != "—" else "—",
                    f"{slow_ms}ms" if slow_ms else None,
                )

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

    if page == "login":
        login_page()
    elif page == "dashboard":
        dashboard_page()
    elif page == "typing":
        typing_page()
    elif page == "result":
        result_page()
    else:
        login_page()


main()

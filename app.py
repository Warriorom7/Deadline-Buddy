
import streamlit as st
import calendar
from datetime import date, datetime
from pathlib import Path
from agent import analyze_notice
from tools import load_tasks, save_task, mark_completed


st.set_page_config(
    page_title="Deadline-Buddy",
    page_icon="📅",
    layout="wide"
)
# Theme selection
if "theme" not in st.session_state:
    st.session_state.theme = "Dark"

theme = st.sidebar.selectbox(
    "🎨 Appearance",
    ["Dark", "Light"],
    key="theme"
)

# Load external CSS
css = Path("style.css").read_text(encoding="utf-8")

# Apply selected theme
theme_css = f"""
<style>
html[data-theme="{theme}"] {{
    color-scheme: {"dark" if theme == "Dark" else "light"};
}}
{css}
</style>
"""

st.markdown(theme_css, unsafe_allow_html=True)


# ================= CSS =================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: Inter, sans-serif;
}

.stApp {
    background:
        radial-gradient(ellipse at 5% 5%, #211443 0%, transparent 32%),
        radial-gradient(ellipse at 95% 5%, #102b4b 0%, transparent 30%),
        #090c18;
    color: #f5f5ff;
}

.block-container {
    max-width: 1500px;
    padding-top: 2rem;
}

[data-testid="stSidebar"] {
    background: #101426;
    border-right: 1px solid #30244e;
}

.hero {
    padding: 35px;
    border-radius: 24px;
    background: linear-gradient(115deg,#39206e,#292b69,#124767);
    border: 1px solid #594b8d;
    margin-bottom: 25px;
}

.hero h1 {
    color: white;
    font-size: 34px;
    font-weight: 800;
}

.hero p {
    color: #d9d8f5;
}

.metric {
    background: linear-gradient(145deg,#1f2440,#14192f);
    border: 1px solid #39345e;
    border-radius: 17px;
    padding: 20px;
    min-height: 115px;
    transition: 0.25s;
}

.metric:hover {
    transform: translateY(-5px);
    border-color: #9875ff;
}

.metric-label {
    color: #aeb5d0;
    font-size: 13px;
}

.metric-value {
    color: white;
    font-size: 30px;
    font-weight: 800;
    margin-top: 10px;
}

.task-card {
    background: #191f38;
    border: 1px solid #39345e;
    border-radius: 14px;
    padding: 17px;
    margin-bottom: 12px;
}

.section-heading {
    font-size: 22px;
    font-weight: 750;
    margin: 28px 0 16px;
}

.panel {
    background: #191f38;
    border: 1px solid #39345e;
    border-radius: 17px;
    padding: 20px;
    margin-bottom: 15px;
}

.priority-high {
    color: #ff7777;
    font-weight: 700;
}

.priority-medium {
    color: #ffd166;
    font-weight: 700;
}

.priority-low {
    color: #64dda4;
    font-weight: 700;
}

div.stButton > button {
    border-radius: 10px;
    background: linear-gradient(100deg,#7045d8,#4166d5);
    color: white;
    border: 1px solid #7654d8;
    font-weight: 650;
}

.stTextArea textarea {
    background: #151a30;
    color: white;
    border-radius: 12px;
    border: 1px solid #45416e;
}

.ai-scanner {
    padding: 25px;
    border-radius: 18px;
    text-align: center;
    background: linear-gradient(120deg,#25164c,#172e52);
    border: 1px solid #7654d8;
    animation: glow 1.5s infinite alternate;
}

.scanner-circle {
    width: 48px;
    height: 48px;
    margin: 0 auto 15px;
    border: 4px solid #59438c;
    border-top: 4px solid #a78bfa;
    border-radius: 50%;
    animation: spin 1s linear infinite;
}

@keyframes spin {
    to { transform: rotate(360deg); }
}

@keyframes glow {
    from { box-shadow: 0 0 8px #50318a; }
    to { box-shadow: 0 0 25px #8658ee; }
}

.calendar-cell {
    background: #191f38;
    border: 1px solid #39345e;
    border-radius: 10px;
    min-height: 85px;
    padding: 9px;
    margin: 3px;
}

.calendar-today {
    border: 2px solid #a78bfa;
    background: #29204d;
}

.calendar-day {
    color: #b9bfd8;
    font-size: 12px;
}

.calendar-event {
    color: #cbbaff;
    font-size: 10px;
    margin-top: 5px;
    overflow-wrap: anywhere;
}

hr {
    border-color: #302b4e;
}
</style>
""", unsafe_allow_html=True)


# ================= HELPERS =================

def get_task_status(task):
    if task.get("completed", False):
        return "Completed"

    deadline = task.get("deadline")

    if not deadline or deadline == "Not mentioned":
        return "No deadline"

    try:
        days = (date.fromisoformat(deadline) - date.today()).days

        if days < 0:
            return "Overdue"
        if days == 0:
            return "Due Today"
        if days <= 3:
            return "Due Soon"

        return "Upcoming"

    except (ValueError, TypeError):
        return "Unknown"


def countdown(task):
    try:
        days = (
            date.fromisoformat(task["deadline"]) - date.today()
        ).days

        if days < 0:
            return f"{abs(days)} days overdue"
        if days == 0:
            return "Due today!"
        if days == 1:
            return "Due tomorrow"

        return f"{days} days left"

    except (ValueError, TypeError, KeyError):
        return "No deadline"


def show_metric(label, value, icon):
    st.markdown(f"""
    <div class="metric">
        <div class="metric-label">{icon} {label}</div>
        <div class="metric-value">{value}</div>
    </div>
    """, unsafe_allow_html=True)


def show_task(task):
    priority = task.get("priority", "Medium").lower()

    priority_class = {
        "high": "priority-high",
        "medium": "priority-medium",
        "low": "priority-low"
    }.get(priority, "")

    st.markdown(f"""
    <div class="task-card">
        <b>{task['title']}</b><br>
        <span class="{priority_class}">
            {task.get('priority', 'Medium')} Priority
        </span>
        <br>
        <span style="color:#aeb5d0;font-size:12px;">
            📅 {task.get('deadline', 'Not mentioned')}
            &nbsp; | &nbsp;
            ⏳ {countdown(task)}
            &nbsp; | &nbsp;
            {get_task_status(task)}
        </span>
    </div>
    """, unsafe_allow_html=True)


def show_calendar(tasks):
    today = date.today()

    col1, col2 = st.columns(2)

    with col1:
        month = st.selectbox(
            "Month",
            list(range(1, 13)),
            index=today.month - 1,
            format_func=lambda x: calendar.month_name[x]
        )

    with col2:
        year = st.selectbox(
            "Year",
            list(range(today.year - 1, today.year + 4)),
            index=1
        )

    st.markdown("### 📅 Deadline Calendar")

    weeks = calendar.monthcalendar(year, month)

    headers = st.columns(7)

    for col, day in zip(
        headers,
        ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
    ):
        col.markdown(f"**{day}**")

    for week in weeks:

        columns = st.columns(7)

        for col, day in zip(columns, week):

            if day == 0:
                col.markdown(
                    '<div class="calendar-cell"></div>',
                    unsafe_allow_html=True
                )
                continue

            current = date(year, month, day)

            day_tasks = []

            for task in tasks:
                try:
                    if date.fromisoformat(task["deadline"]) == current:
                        day_tasks.append(task)
                except (ValueError, TypeError, KeyError):
                    pass

            today_class = (
                "calendar-today" if current == today else ""
            )

            events = ""

            for task in day_tasks[:2]:
                events += (
                    f'<div class="calendar-event">'
                    f'• {task["title"][:22]}'
                    f'</div>'
                )

            if len(day_tasks) > 2:
                events += (
                    f'<div class="calendar-event">'
                    f'+{len(day_tasks)-2} more'
                    f'</div>'
                )

            col.markdown(f"""
            <div class="calendar-cell {today_class}">
                <b>{day}</b>
                {events}
            </div>
            """, unsafe_allow_html=True)


# ================= SIDEBAR =================

with st.sidebar:
    st.markdown("# 📅 Deadline-Buddy")
    st.caption("YOUR PERSONAL AI STUDENT ASSISTANT")
    st.divider()

    page = st.radio(
        "WORKSPACE",
        [
            "Dashboard",
            "AI Notice Analyzer",
            "My Tasks",
            "Calendar"
        ]
    )

    st.divider()
    st.markdown("### ✨ Gemini AI")
    st.caption("Your intelligent academic companion.")
    st.caption("Version 3.0")


# ================= DATA =================

tasks = load_tasks()

total = len(tasks)
completed = sum(t.get("completed", False) for t in tasks)
pending = total - completed
overdue = sum(get_task_status(t) == "Overdue" for t in tasks)


# ================= DASHBOARD =================

if page == "Dashboard":

    st.markdown("""
    <div class="hero">
        <p>YOUR PERSONAL PRODUCTIVITY SPACE</p>
        <h1>Never Miss a Deadline Again. ✨</h1>
        <p>Let AI organize your college life while you focus on learning.</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(
        '<div class="section-heading">📊 Productivity Overview</div>',
        unsafe_allow_html=True
    )

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        show_metric("Total Tasks", total, "📋")
    with c2:
        show_metric("Pending", pending, "⏳")
    with c3:
        show_metric("Completed", completed, "✅")
    with c4:
        show_metric("Overdue", overdue, "⚠️")

    left, right = st.columns([1.5, 1])

    with left:
        st.markdown(
            '<div class="section-heading">🚀 Recent Tasks</div>',
            unsafe_allow_html=True
        )

        recent = sorted(
            tasks,
            key=lambda t: t.get("created_at", ""),
            reverse=True
        )[:5]

        if recent:
            for task in recent:
                show_task(task)
        else:
            st.info("No tasks yet. Analyze your first college notice!")

    with right:
        st.markdown(
            '<div class="section-heading">🎯 Today\'s Focus</div>',
            unsafe_allow_html=True
        )

        due_today = sum(
            get_task_status(t) == "Due Today" for t in tasks
        )

        due_soon = sum(
            get_task_status(t) == "Due Soon" for t in tasks
        )

        st.markdown(f"""
        <div class="panel">
            <span style="color:#b9a3ff;font-weight:700;">
                DAILY PRIORITIES
            </span>
            <h1>{due_today}</h1>
            <span style="color:#aeb5d0;">Tasks due today</span>
            <hr>
            <b>{due_soon}</b> tasks due within 3 days
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        <div class="panel">
            <b>✨ PRODUCTIVITY TIP</b>
            <h3>Small steps create big progress.</h3>
            <span style="color:#aeb5d0;">
                Complete your important tasks one by one.
            </span>
        </div>
        """, unsafe_allow_html=True)

    st.markdown(
        '<div class="section-heading">📅 Upcoming Deadlines</div>',
        unsafe_allow_html=True
    )

    upcoming = [
        t for t in tasks
        if not t.get("completed", False)
        and get_task_status(t) in ["Upcoming", "Due Today", "Due Soon"]
    ]

    upcoming.sort(
        key=lambda t: date.fromisoformat(t["deadline"])
        if get_task_status(t) != "No deadline" else date.max
    )

    if upcoming:
        for task in upcoming[:5]:
            show_task(task)
    else:
        st.success("No upcoming deadlines!")

    st.markdown("### 🏆 Completion Progress")

    if total:
        st.progress(completed / total)
        st.caption(
            f"{completed} of {total} tasks completed "
            f"({round(completed / total * 100)}%)"
        )
    else:
        st.info("Your productivity journey starts here!")


# ================= AI ANALYZER =================

elif page == "AI Notice Analyzer":

    st.markdown("# 🤖 AI Notice Analyzer")
    st.caption("Transform college notices into actionable tasks.")

    st.markdown("""
    <div class="panel">
        <b>✨ INTELLIGENT NOTICE PROCESSING</b>
        <h3>Your notices. Understood by AI.</h3>
        <span style="color:#aeb5d0;">
            Paste your college circular or assignment announcement.
        </span>
    </div>
    """, unsafe_allow_html=True)

    notice = st.text_area(
        "Paste your college notice",
        height=220,
        placeholder="Paste your college notice here..."
    )

    if st.button("✨ Analyze Notice", use_container_width=True):

        if not notice.strip():
            st.warning("Please paste a notice first.")

        else:

            st.markdown("""
            <div class="ai-scanner">
                <div class="scanner-circle"></div>
                <h3>Gemini AI is scanning your notice...</h3>
                <p>Extracting deadlines, tasks and important details.</p>
            </div>
            """, unsafe_allow_html=True)

            try:
                with st.spinner("Processing notice..."):
                    result = analyze_notice(notice)

                st.session_state.preview = result

                st.rerun()

            except Exception as e:
                st.error(f"Analysis failed: {e}")

    if "preview" in st.session_state:

        result = st.session_state.preview

        st.divider()

        st.markdown("### 📝 AI Summary")
        st.info(result.get("summary", "No summary available."))

        st.markdown("### 💰 Fee Information")
        st.write(result.get("fees", "Not mentioned"))

        extracted = result.get("tasks", [])

        if extracted:

            st.markdown("### 📌 Extracted Tasks")

            selected = []
            existing = load_tasks()

            for i, task in enumerate(extracted):

                duplicate = any(
                    old["title"].strip().lower()
                    == task["title"].strip().lower()
                    and old["deadline"] == task["deadline"]
                    for old in existing
                )

                checked = st.checkbox(
                    f"{task['title']} | {task['deadline']} | "
                    f"{task['priority']} Priority",
                    value=not duplicate,
                    disabled=duplicate,
                    key=f"approve_{i}"
                )

                if checked and not duplicate:
                    selected.append(task)

                if duplicate:
                    st.caption("Already exists in your task list.")

            if st.button(
                "✅ Approve & Save Selected Tasks",
                use_container_width=True
            ):

                saved_count = 0

                for task in selected:
                    saved = save_task(
                        title=task["title"],
                        deadline=task["deadline"],
                        priority=task["priority"],
                        description=task.get("description", "")
                    )

                    if saved:
                        saved_count += 1

                st.success(f"{saved_count} tasks saved!")

                st.session_state.pop("preview", None)
                st.rerun()

        else:
            st.info("No actionable tasks found.")


# ================= MY TASKS =================

elif page == "My Tasks":

    st.markdown("# 📋 My Tasks")
    st.caption("Manage all your academic responsibilities.")

    filter_status = st.selectbox(
        "Filter",
        ["All", "Pending", "Completed", "Overdue", "Due Soon", "Due Today"]
    )

    filtered = []

    for task in tasks:

        status = get_task_status(task)

        if filter_status == "All":
            filtered.append(task)

        elif filter_status == "Pending" and not task.get("completed", False):
            filtered.append(task)

        elif status == filter_status:
            filtered.append(task)

    st.caption(f"{len(filtered)} task(s) found")

    if not filtered:
        st.info("No tasks found.")

    for task in filtered:

        with st.container(border=True):

            left, right = st.columns([5, 1])

            with left:
                st.markdown(f"### {task['title']}")
                st.caption(
                    f"📅 {task.get('deadline', 'Not mentioned')} | "
                    f"⏳ {countdown(task)} | "
                    f"{task.get('priority', 'Medium')} Priority"
                )

                st.write(task.get("description", ""))

            with right:

                if not task.get("completed", False):

                    if st.button(
                        "Complete",
                        key=f"complete_{task['id']}"
                    ):
                        mark_completed(task["id"])
                        st.rerun()

                else:
                    st.success("Done ✓")


# ================= CALENDAR =================

elif page == "Calendar":

    st.markdown("# 🗓️ Deadline Calendar")

    st.caption(
        "Visualize your academic deadlines month by month."
    )

    show_calendar(tasks)

    st.divider()

    st.markdown("### 📌 All Scheduled Deadlines")

    scheduled = [
        t for t in tasks
        if get_task_status(t) != "No deadline"
        and get_task_status(t) != "Unknown"
    ]

    scheduled.sort(
        key=lambda t: date.fromisoformat(t["deadline"])
    )

    if scheduled:
        for task in scheduled:
            show_task(task)
    else:
        st.info("No scheduled deadlines yet.")

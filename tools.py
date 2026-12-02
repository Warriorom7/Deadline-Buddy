
import json
import os
from datetime import datetime

TASKS_FILE = "data/tasks.json"


def load_tasks():
    """Load all saved tasks."""

    os.makedirs("data", exist_ok=True)

    if not os.path.exists(TASKS_FILE):
        return []

    with open(TASKS_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_task(title, deadline, priority, description=""):
    """Save a task only if it is not already present."""

    tasks = load_tasks()

    # Prevent duplicate tasks
    for task in tasks:
        if (
            task["title"].strip().lower() == title.strip().lower()
            and task["deadline"] == deadline
        ):
            return None

    new_task = {
        "id": max((t["id"] for t in tasks), default=0) + 1,
        "title": title,
        "deadline": deadline,
        "priority": priority,
        "description": description,
        "completed": False,
        "created_at": datetime.now().isoformat()
    }

    tasks.append(new_task)

    with open(TASKS_FILE, "w", encoding="utf-8") as file:
        json.dump(tasks, file, indent=4)

    return new_task


def mark_completed(task_id):
    """Mark a task as completed."""

    tasks = load_tasks()

    for task in tasks:
        if task["id"] == task_id:
            task["completed"] = True

            with open(TASKS_FILE, "w", encoding="utf-8") as file:
                json.dump(tasks, file, indent=4)

            return True

    return False

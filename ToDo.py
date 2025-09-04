import json
import csv
from datetime import datetime
from pathlib import Path

DATA_FILE = Path("tasks.json")
DATE_FMT = "%m/%d/%Y"   # US default


# -------------------- Storage --------------------
def load_tasks():
    if not DATA_FILE.exists():
        return []
    try:
        with DATA_FILE.open("r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        print("Warning: tasks.json was corrupted; starting fresh.")
        return []


def save_tasks(tasks):
    with DATA_FILE.open("w", encoding="utf-8") as f:
        json.dump(tasks, f, indent=2)


# -------------------- Helpers --------------------
def parse_date(s: str) -> str | None:
    s = s.strip()
    if not s:
        return None
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(s, fmt).strftime(DATE_FMT)
        except ValueError:
            continue
    raise ValueError("Date must be in MM/DD/YYYY (or YYYY-MM-DD).")


def input_priority(prompt="Priority [Low/Medium/High] (default=Medium): ") -> str:
    s = input(prompt).strip().title()
    if not s:
        return "Medium"
    if s not in ["Low", "Medium", "High"]:
        print("Invalid priority; using 'Medium'.")
        return "Medium"
    return s


def next_id(tasks):
    return (max((t["id"] for t in tasks), default=0) + 1) if tasks else 1


def human_status(t):
    status = "✓ Done" if t["completed"] else "⏳ Pending"
    due = t["due_date"] or "-"
    return f'{status} | Due: {due} | Pri: {t["priority"]}'


def list_tasks(tasks, show="all", order="due"):
    filtered = tasks
    if show == "pending":
        filtered = [t for t in tasks if not t["completed"]]
    elif show == "completed":
        filtered = [t for t in tasks if t["completed"]]

    if order == "due":
        filtered.sort(key=lambda t: (
            t["due_date"] is None,
            datetime.strptime(t["due_date"], DATE_FMT) if t["due_date"] else datetime.max
        ))
    elif order == "priority":
        priority_order = {"High": 0, "Medium": 1, "Low": 2}
        filtered.sort(key=lambda t: priority_order.get(t["priority"], 1))

    if not filtered:
        print("(no tasks)")
        return

    print("\n#  ID  Title")
    print("   ---- ------------------------------------------------------------")
    for i, t in enumerate(filtered, 1):
        print(f"{i:>2}. {t['id']:>3}  {t['title']}")
        print(f"      {human_status(t)}")
        if t.get("notes"):
            print(f"      Notes: {t['notes']}")
    print()


def pick_task_by_id(tasks, prompt="Enter task ID: "):
    try:
        tid = int(input(prompt).strip())
    except ValueError:
        print("Enter a numeric ID.")
        return None
    for t in tasks:
        if t["id"] == tid:
            return t
    print("Task ID not found.")
    return None


# -------------------- Commands --------------------
def cmd_add(tasks):
    title = input("Task title: ").strip()
    if not title:
        print("Title cannot be empty.")
        return

    try:
        due = parse_date(input("Due date (MM/DD/YYYY, blank=none): "))
    except ValueError as e:
        print(e)
        return

    priority = input_priority()
    notes = input("Notes (optional): ").strip()

    task = {
        "id": next_id(tasks),
        "title": title,
        "due_date": due,
        "priority": priority,
        "completed": False,
        "created_at": datetime.now().strftime("%m/%d/%Y %H:%M:%S"),
        "notes": notes,
    }
    tasks.append(task)
    save_tasks(tasks)
    print("✅ Task added.")


def cmd_complete(tasks, done=True):
    list_tasks(tasks, show="pending" if done else "completed")
    t = pick_task_by_id(tasks, "Enter task ID: ")
    if not t:
        return
    t["completed"] = done
    save_tasks(tasks)
    print("Updated.")


def cmd_edit(tasks):
    list_tasks(tasks)
    t = pick_task_by_id(tasks)
    if not t:
        return

    new_title = input(f"Title [{t['title']}]: ").strip() or t["title"]
    try:
        raw_due = input(f"Due date [{t['due_date'] or ''}]: ")
        new_due = parse_date(raw_due) if raw_due.strip() else t["due_date"]
    except ValueError as e:
        print(e)
        return
    new_priority = input_priority(f"Priority [{t['priority']}] (Low/Medium/High): ") or t["priority"]
    new_notes = input(f"Notes [{t.get('notes','')}]: ").strip() or t.get("notes","")

    t.update({"title": new_title, "due_date": new_due, "priority": new_priority, "notes": new_notes})
    save_tasks(tasks)
    print("✏️  Task edited.")


def cmd_delete(tasks):
    list_tasks(tasks)
    t = pick_task_by_id(tasks)
    if not t:
        return
    confirm = input(f"Delete '{t['title']}'? (y/N): ").strip().lower()
    if confirm == "y":
        tasks.remove(t)
        save_tasks(tasks)
        print("🗑️  Deleted.")


def cmd_list(tasks):
    print("\nFilters: [A]ll, [P]ending, [C]ompleted")
    show = input("Choose filter (A/P/C, default=A): ").strip().lower()
    show = {"a": "all", "p": "pending", "c": "completed"}.get(show, "all")

    print("Sort by: [D]ue date, [R]iority")
    order = input("Choose sort (D/R, default=D): ").strip().lower()
    order = "priority" if order == "r" else "due"

    list_tasks(tasks, show=show, order=order)


def cmd_export_csv(tasks):
    if not tasks:
        print("No tasks to export.")
        return
    fname = input("CSV file name (default=tasks.csv): ").strip() or "tasks.csv"
    with open(fname, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id","title","completed","due_date","priority","created_at","notes"])
        w.writeheader()
        for t in tasks:
            w.writerow(t)
    print(f"📤 Exported to {fname}")


# -------------------- Menu --------------------
def main():
    tasks = load_tasks()
    menu = {
        "1": ("Add task", lambda: cmd_add(tasks)),
        "2": ("List / filter tasks", lambda: cmd_list(tasks)),
        "3": ("Mark task COMPLETE", lambda: cmd_complete(tasks, True)),
        "4": ("Mark task PENDING", lambda: cmd_complete(tasks, False)),
        "5": ("Edit task", lambda: cmd_edit(tasks)),
        "6": ("Delete task", lambda: cmd_delete(tasks)),
        "7": ("Export to CSV", lambda: cmd_export_csv(tasks)),
        "8": ("Exit", None),
    }

    while True:
        print("\n--- To-Do List (JSON, US Dates) ---")
        for k, (label, _) in menu.items():
            print(f"{k}. {label}")
        choice = input("Choose an option: ").strip()

        if choice == "8":
            print("Goodbye 👋")
            break
        action = menu.get(choice)
        if not action:
            print("Invalid choice.")
            continue
        try:
            action[1]()  # run handler
        except KeyboardInterrupt:
            print("\n(Interrupted)")
        except Exception as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    main()


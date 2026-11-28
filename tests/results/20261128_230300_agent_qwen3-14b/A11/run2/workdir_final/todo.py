import json
import os
import sys

TODO_FILE = 'todo.json'


def load_todos():
    if not os.path.exists(TODO_FILE):
        return []
    with open(TODO_FILE, 'r') as f:
        return json.load(f)

def save_todos(todos):
    with open(TODO_FILE, 'w') as f:
        json.dump(todos, f, indent=2)

def add_todo(text):
    todos = load_todos()
    todos.append({'text': text, 'done': False})
    save_todos(todos)

def list_todos():
    todos = load_todos()
    for i, todo in enumerate(todos, 1):
        status = '[x]' if todo['done'] else '[ ]'
        print(f"{i}. {status} {todo['text']}")

def mark_done(index):
    todos = load_todos()
    if 1 <= index <= len(todos):
        todos[index-1]['done'] = True
        save_todos(todos)

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: todo.py <command> [args]", file=sys.stderr)
        sys.exit(1)

    command = sys.argv[1]

    if command == 'add':
        if len(sys.argv) < 3:
            print("Usage: todo.py add <text>", file=sys.stderr)
            sys.exit(1)
        add_todo(sys.argv[2])
    elif command == 'list':
        list_todos()
    elif command == 'done':
        if len(sys.argv) < 3:
            print("Usage: todo.py done <index>", file=sys.stderr)
            sys.exit(1)
        try:
            index = int(sys.argv[2])
            mark_done(index)
        except ValueError:
            print("Index must be a number.", file=sys.stderr)
            sys.exit(1)
    else:
        print(f"Unknown command: {command}", file=sys.stderr)
        sys.exit(1)
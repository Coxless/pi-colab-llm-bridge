import json
import sys
import os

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
    for i, todo in enumerate(todos):
        status = '[x]' if todo['done'] else '[ ]'
        print(f'{i + 1}. {status} {todo["text"]}')
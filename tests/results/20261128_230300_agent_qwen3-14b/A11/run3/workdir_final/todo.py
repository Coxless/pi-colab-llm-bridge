import json
import os
import sys

def load_todos():
    if not os.path.exists('todo.json'):
        return []
    with open('todo.json', 'r') as f:
        return json.load(f)

def save_todos(todos):
    with open('todo.json', 'w') as f:
        json.dump(todos, f, indent=2)

def add_todo(text):
    todos = load_todos()
    todos.append({'text': text, 'done': False})
    save_todos(todos)

def list_todos():
    todos = load_todos()
    for i, todo in enumerate(todos):
        status = '[x]' if todo['done'] else '[ ]'
        print(f"{i+1}. {status} {todo['text']}")

def mark_done(index):
    todos = load_todos()
    if 0 <= index < len(todos):
        todos[index]['done'] = True
        save_todos(todos)

def main():
    if len(sys.argv) < 2:
        print("Usage: todo.py add <text> | list | done <index>")
        return
    
    if sys.argv[1] == 'add' and len(sys.argv) >= 3:
        add_todo(' '.join(sys.argv[2:]))
    elif sys.argv[1] == 'list':
        list_todos()
    elif sys.argv[1] == 'done' and len(sys.argv) >= 3:
        try:
            index = int(sys.argv[2]) - 1
            mark_done(index)
        except ValueError:
            print("Invalid index. Please provide a number.")

if __name__ == '__main__':
    main()
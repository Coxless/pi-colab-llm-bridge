import sys
import json
import argparse

def main():
    parser = argparse.ArgumentParser(description='TODO CLI app')
    subparsers = parser.add_subparsers(dest='command')

    # Add command
    add_parser = subparsers.add_parser('add', help='Add a new task')
    add_parser.add_argument('text', help='Task text')

    # List command
    list_parser = subparsers.add_parser('list', help='List all tasks')

    # Done command
    done_parser = subparsers.add_parser('done', help='Mark a task as done')
    done_parser.add_argument('index', type=int, help='Task number')

    args = parser.parse_args(sys.argv[1:])

    if args.command == 'add':
        text = args.text
        try:
            with open('todo.json', 'r') as f:
                todos = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            todos = []
        todos.append({'text': text, 'completed': False})
        with open('todo.json', 'w') as f:
            json.dump(todos, f, indent=2)
        print(f"Added: {text}")
    elif args.command == 'list':
        try:
            with open('todo.json', 'r') as f:
                todos = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            todos = []
        if not todos:
            print("No tasks.")
            return
        for i, todo in enumerate(todos, 1):
            status = '[x]' if todo['completed'] else '[ ]'
            print(f"{i}. {status} {todo['text']}")
    elif args.command == 'done':
        index = args.index - 1
        try:
            with open('todo.json', 'r') as f:
                todos = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            todos = []
        if 0 <= index < len(todos):
            todos[index]['completed'] = True
            with open('todo.json', 'w') as f:
                json.dump(todos, f, indent=2)
            print(f"Marked task {index + 1} as done.")
        else:
            print("Task not found.")
    else:
        print(f"Unknown command: {args.command}")

if __name__ == '__main__':
    main()
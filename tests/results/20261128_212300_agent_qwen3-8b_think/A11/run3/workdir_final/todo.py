import json
import argparse
import sys

def main():
    parser = argparse.ArgumentParser(description='TODO CLI')
    subparsers = parser.add_subparsers()

    # Add command
    add_parser = subparsers.add_parser('add', help='Add a new task')
    add_parser.add_argument('text', nargs=1, help='Task text')
    add_parser.set_defaults(func=add_task)

    # List command
    list_parser = subparsers.add_parser('list', help='List all tasks')
    list_parser.set_defaults(func=list_tasks)

    # Done command
    done_parser = subparsers.add_parser('done', help='Mark a task as done')
    done_parser.add_argument('index', type=int, help='Task index')
    done_parser.set_defaults(func=mark_done)

    args = parser.parse_args()
    if not hasattr(args, 'func'):
        parser.print_help()
        return

    args.func(args)

def add_task(args):
    text = args.text[0]
    tasks = read_tasks()
    tasks.append({'text': text, 'completed': False})
    write_tasks(tasks)

def list_tasks(args):
    tasks = read_tasks()
    for i, task in enumerate(tasks, 1):
        status = '[x]' if task['completed'] else '[ ]'
        print(f"{i}. {status} {task['text']}")

def mark_done(args):
    index = args.index - 1  # convert to 0-based index
    tasks = read_tasks()
    if 0 <= index < len(tasks):
        tasks[index]['completed'] = True
        write_tasks(tasks)
    else:
        print("Invalid task number")

def read_tasks():
    try:
        with open('todo.json', 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []

def write_tasks(tasks):
    with open('todo.json', 'w') as f:
        json.dump(tasks, f, indent=2)

if __name__ == '__main__':
    main()
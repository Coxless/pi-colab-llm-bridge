import sys
import json
import os

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 todo.py <command>")
        sys.exit(1)

    command = sys.argv[1]

    if command == 'add':
        if len(sys.argv) < 4:
            print("Usage: python3 todo.py add ""<text>""")
            sys.exit(1)
        text = sys.argv[2].strip()
        
        if os.path.exists('todo.json'):
            with open('todo.json', 'r') as f:
                tasks = json.load(f)
        else:
            tasks = []
        
        tasks.append({'text': text, 'done': False})
        with open('todo.json', 'w') as f:
            json.dump(tasks, f, indent=2)
        print(f"Added: {text}")

    elif command == 'list':
        if not os.path.exists('todo.json'):
            print("No tasks.")
            return
        
        with open('todo.json', 'r') as f:
            tasks = json.load(f)
        
        if not tasks:
            print("No tasks.")
            return
        
        for i, task in enumerate(tasks, 1):
            status = '[x]' if task['done'] else '[ ]'
            print(f"{i}. {status} {task['text']}")

    elif command == 'done':
        if len(sys.argv) < 3:
            print("Usage: python3 todo.py done <number>")
            sys.exit(1)
        
        try:
            num = int(sys.argv[2]) - 1
        except ValueError:
            print("Invalid number.")
            sys.exit(1)
        
        if not os.path.exists('todo.json'):
            print("No tasks.")
            sys.exit(1)
        
        with open('todo.json', 'r') as f:
            tasks = json.load(f)
        
        if num < 0 or num >= len(tasks):
            print("Invalid task number.")
            sys.exit(1)
        
        tasks[num]['done'] = True
        with open('todo.json', 'w') as f:
            json.dump(tasks, f, indent=2)
        print(f"Marked task {num+1} as done.")

    else:
        print(f"Unknown command: {command}")
        sys.exit(1)

if __name__ == "__main__":
    main()
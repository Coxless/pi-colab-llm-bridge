import unittest
import subprocess
import json
import os

class TestTodo(unittest.TestCase):
    def setUp(self):
        self.file_path = 'todo.json'
        # Ensure the file exists with empty list
        with open(self.file_path, 'w') as f:
            json.dump([], f)

    def test_add(self):
        # Run add command
        result = subprocess.run(['python3', 'todo.py', 'add', 'Test task'], capture_output=True, text=True)
        # Check the file has the new task
        with open(self.file_path, 'r') as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['text'], 'Test task')
        self.assertEqual(data[0]['completed'], False)

    def test_list(self):
        # Add a task first
        subprocess.run(['python3', 'todo.py', 'add', 'List test'], capture_output=True, text=True)
        # Run list command and capture output
        result = subprocess.run(['python3', 'todo.py', 'list'], capture_output=True, text=True)
        self.assertEqual(result.stdout.strip(), '1. [ ] List test')

    def test_done(self):
        # Add a task
        subprocess.run(['python3', 'todo.py', 'add', 'Done test'], capture_output=True, text=True)
        # Run done command
        result = subprocess.run(['python3', 'todo.py', 'done', '1'], capture_output=True, text=True)
        # Check the file has the updated status
        with open(self.file_path, 'r') as f:
            data = json.load(f)
        self.assertEqual(data[0]['completed'], True)

    def test_done_invalid(self):
        # Try to mark a non-existent task
        result = subprocess.run(['python3', 'todo.py', 'done', '1'], capture_output=True, text=True)
        self.assertIn("Task not found.", result.stderr)

    def test_list_empty(self):
        # List when no tasks
        result = subprocess.run(['python3', 'todo.py', 'list'], capture_output=True, text=True)
        self.assertEqual(result.stdout.strip(), "No tasks.")

if __name__ == '__main__':
    unittest.main()
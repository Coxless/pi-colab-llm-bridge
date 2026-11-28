import unittest
import json
import subprocess
import os

class TestTodo(unittest.TestCase):
    def setUp(self):
        # Ensure the test file is clean
        self.file_path = 'todo.json'
        if os.path.exists(self.file_path):
            os.remove(self.file_path)

    def test_add_task(self):
        # Run add command
        subprocess.run(['python3', 'todo.py', 'add', 'Test task'], check=True)
        # Check the file content
        with open(self.file_path, 'r') as f:
            tasks = json.load(f)
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['text'], 'Test task')
        self.assertFalse(tasks[0]['completed'])

    def test_list_tasks(self):
        # Add a task first
        subprocess.run(['python3', 'todo.py', 'add', 'List test'], check=True)
        # Run list command and capture output
        result = subprocess.run(['python3', 'todo.py', 'list'], capture_output=True, text=True)
        self.assertIn('1. [ ] List test', result.stdout)

    def test_mark_done(self):
        # Add a task
        subprocess.run(['python3', 'todo.py', 'add', 'Done test'], check=True)
        # Mark as done
        subprocess.run(['python3', 'todo.py', 'done', '1'], check=True)
        # Check the file content
        with open(self.file_path, 'r') as f:
            tasks = json.load(f)
        self.assertTrue(tasks[0]['completed'])

if __name__ == '__main__':
    unittest.main()
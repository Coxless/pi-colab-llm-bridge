import unittest
import json
import os
import tempfile
import subprocess

class TestTodo(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        os.chdir(self.temp_dir.name)
        self.todo_file = 'todo.json'

    def test_add(self):
        subprocess.run(['python3', 'todo.py', 'add', 'Test task'], check=True)
        with open(self.todo_file, 'r') as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['text'], 'Test task')
        self.assertFalse(data[0]['done'])

    def test_list(self):
        subprocess.run(['python3', 'todo.py', 'add', 'List task'], check=True)
        result = subprocess.run(['python3', 'todo.py', 'list'], capture_output=True, text=True)
        self.assertIn("1. [ ] List task", result.stdout)

    def test_done(self):
        subprocess.run(['python3', 'todo.py', 'add', 'Done task'], check=True)
        subprocess.run(['python3', 'todo.py', 'done', '1'], check=True)
        with open(self.todo_file, 'r') as f:
            data = json.load(f)
        self.assertTrue(data[0]['done'])

    def test_invalid_done(self):
        subprocess.run(['python3', 'todo.py', 'add', 'Invalid task'], check=True)
        result = subprocess.run(['python3', 'todo.py', 'done', '2'], capture_output=True, text=True)
        self.assertIn("Invalid task number.", result.stderr)

    def test_list_empty(self):
        result = subprocess.run(['python3', 'todo.py', 'list'], capture_output=True, text=True)
        self.assertIn("No tasks.", result.stdout)

if __name__ == '__main__':
    unittest.main()
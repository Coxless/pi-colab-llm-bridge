import json
import subprocess
import tempfile
import os
import unittest

class TestTodo(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        os.chdir(self.temp_dir)

    def tearDown(self):
        os.chdir('/')
        # Clean up the temporary directory
        for filename in os.listdir(self.temp_dir):
            file_path = os.path.join(self.temp_dir, filename)
            try:
                if os.path.isfile(file_path):
                    os.unlink(file_path)
                elif os.path.isdir(file_path):
                    os.rmdir(file_path)
            except Exception as e:
                print(f"Error cleaning up {file_path}: {e}")
        os.rmdir(self.temp_dir)

    def test_add_and_list(self):
        # Add a todo
        subprocess.run(['python3', 'todo.py', 'add', 'Test task'], check=True)

        # List todos and check output
        result = subprocess.run(['python3', 'todo.py', 'list'], capture_output=True, text=True)
        self.assertIn("1. [ ] Test task", result.stdout)

    def test_mark_done(self):
        # Add a todo
        subprocess.run(['python3', 'todo.py', 'add', 'Test task'], check=True)

        # Mark it as done
        subprocess.run(['python3', 'todo.py', 'done', '1'], check=True)

        # List todos and check output
        result = subprocess.run(['python3', 'todo.py', 'list'], capture_output=True, text=True)
        self.assertIn("1. [x] Test task", result.stdout)

    def test_invalid_index(self):
        # Add a todo
        subprocess.run(['python3', 'todo.py', 'add', 'Test task'], check=True)

        # Try to mark as done with invalid index
        result = subprocess.run(['python3', 'todo.py', 'done', 'invalid'], capture_output=True, text=True, check=False)
        self.assertIn("Index must be a number.", result.stderr)

    def test_unknown_command(self):
        result = subprocess.run(['python3', 'todo.py', 'invalid'], capture_output=True, text=True, check=False)
        self.assertIn("Unknown command: invalid", result.stderr)

if __name__ == '__main__':
    unittest.main()
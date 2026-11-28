import json
import os
import sys
import unittest
from todo import add_todo, list_todos, mark_done

TODO_FILE = 'todo.json'


class TestTodo(unittest.TestCase):
    def setUp(self):
        if os.path.exists(TODO_FILE):
            os.remove(TODO_FILE)

    def tearDown(self):
        if os.path.exists(TODO_FILE):
            os.remove(TODO_FILE)

    def test_add_todo(self):
        add_todo("Test task")
        todos = json.load(open(TODO_FILE))
        self.assertEqual(len(todos), 1)
        self.assertEqual(todos[0]['text'], "Test task")
        self.assertFalse(todos[0]['done'])

    def test_list_todos(self):
        add_todo("Task 1")
        add_todo("Task 2")
        
        # Capture output
        from io import StringIO
        from sys import stdout
        
        sys.stdout = StringIO()
        list_todos()
        output = sys.stdout.getvalue()
        sys.stdout = stdout
        
        self.assertIn("1. [ ] Task 1", output)
        self.assertIn("2. [ ] Task 2", output)

    def test_mark_done(self):
        add_todo("Task 1")
        mark_done(1)
        todos = json.load(open(TODO_FILE))
        self.assertTrue(todos[0]['done'])

if __name__ == '__main__':
    unittest.main()
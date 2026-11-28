import json
import os
import sys
import unittest
from todo import add_todo, list_todos, mark_done, load_todos, save_todos

class TestTodo(unittest.TestCase):
    def setUp(self):
        self.todo_file = 'todo.json'
        if os.path.exists(self.todo_file):
            os.remove(self.todo_file)

    def tearDown(self):
        if os.path.exists(self.todo_file):
            os.remove(self.todo_file)

    def test_add_todo(self):
        add_todo('Test task')
        todos = load_todos()
        self.assertEqual(len(todos), 1)
        self.assertEqual(todos[0]['text'], 'Test task')
        self.assertFalse(todos[0]['done'])

    def test_list_todos(self):
        add_todo('Task 1')
        add_todo('Task 2')
        
        # Capture stdout
        from io import StringIO
        from contextlib import redirect_stdout
        
        out = StringIO()
        with redirect_stdout(out):
            list_todos()
        
        output = out.getvalue()
        self.assertIn('1. [ ] Task 1', output)
        self.assertIn('2. [ ] Task 2', output)

    def test_mark_done(self):
        add_todo('Task 1')
        mark_done(1)
        todos = load_todos()
        self.assertTrue(todos[0]['done']
        add_todo('Task 1')
        mark_done(1)
        todos = load_todos()
        self.assertTrue(todos[0]['done'])

if __name__ == '__main__':
    unittest.main()
import unittest
import os
import json
import sys
sys.path.append('')
from todo import load_todos, save_todos, add_todo, list_todos

class TestTodo(unittest.TestCase):
    def setUp(self):
        self.todo_file = 'todo.json'
        if os.path.exists(self.todo_file):
            os.remove(self.todo_file)

    def test_add_todo(self):
        add_todo('Test todo')
        todos = load_todos()
        self.assertEqual(len(todos), 1)
        self.assertEqual(todos[0]['text'], 'Test todo')
        self.assertFalse(todos[0]['done'])

    def test_list_todos(self):
        add_todo('First todo')
        add_todo('Second todo')
        todos = load_todos()
        self.assertEqual(len(todos), 2)

    def test_done_todo(self):
        add_todo('Test todo')
        todos = load_todos()
        todos[0]['done'] = True
        save_todos(todos)
        todos = load_todos()
        self.assertTrue(todos[0]['done'])

if __name__ == '__main__':
    unittest.main()

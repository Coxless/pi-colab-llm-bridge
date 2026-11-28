import unittest
import os
import json
import sys
import todo

TODO_FILE = 'todo.json'

class TestTodo(unittest.TestCase):
    def setUp(self):
        if os.path.exists(TODO_FILE):
            os.remove(TODO_FILE)

    def test_add_todo(self):
        todo.add_todo('Test todo')
        with open(TODO_FILE, 'r') as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['text'], 'Test todo')
        self.assertEqual(data[0]['done'], False)

    def test_list_todos(self):
        todo.add_todo('Test todo')
        todo.add_todo('Another todo')
        todos = todo.load_todos()
        self.assertEqual(len(todos), 2)
        self.assertEqual(todos[0]['text'], 'Test todo')
        self.assertEqual(todos[1]['text'], 'Another todo')

    def test_done_todo(self):
        todo.add_todo('Test todo')
        todo.done_todo(1)
        todos = todo.load_todos()
        self.assertEqual(todos[0]['done'], True)

if __name__ == '__main__':
    unittest.main()
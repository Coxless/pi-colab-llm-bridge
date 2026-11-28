import unittest
import os
import json
import sys
import todo

class TestTodoApp(unittest.TestCase):
    def setUp(self):
        self.todo_file = 'todo.json'
        if os.path.exists(self.todo_file):
            os.remove(self.todo_file)

    def test_add_todo(self):
        todo.add_todo('Test todo')
        with open(self.todo_file, 'r') as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['text'], 'Test todo')
        self.assertFalse(data[0]['done'])

    def test_list_todos(self):
        todo.add_todo('Test todo')
        todos = todo.load_todos()
        self.assertEqual(len(todos), 1)
        self.assertEqual(todos[0]['text'], 'Test todo')
        self.assertFalse(todos[0]['done'])

    def test_done_todo(self):
        todo.add_todo('Test todo')
        todo.done_todo(1)
        todos = todo.load_todos()
        self.assertEqual(len(todos), 1)
        self.assertEqual(todos[0]['text'], 'Test todo')
        self.assertTrue(todos[0]['done'])

if __name__ == '__main__':
    unittest.main()
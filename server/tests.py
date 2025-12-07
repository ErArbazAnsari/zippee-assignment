import unittest
import json
import os
import tempfile
from main import create_app
from db.db import init_db, get_db


class TaskManagerAPITestCase(unittest.TestCase):
    """Unit tests for Task Manager API"""

    def setUp(self):
        """Set up test client and temporary database"""
        self.db_fd, self.db_path = tempfile.mkstemp()
        self.app = create_app()
        self.app.config['DATABASE'] = self.db_path
        self.app.config['TESTING'] = True
        
        with self.app.app_context():
            init_db()
        
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def tearDown(self):
        """Clean up temporary database"""
        self.ctx.pop()
        os.close(self.db_fd)
        os.unlink(self.db_path)

    def register_user(self, username='testuser', email='test@example.com', password='password123'):
        """Helper method to register a user"""
        return self.client.post('/auth/register', json={
            'username': username,
            'email': email,
            'password': password
        })

    def login_user(self, username='testuser', password='password123'):
        """Helper method to login a user"""
        return self.client.post('/auth/login', json={
            'username': username,
            'password': password
        })

    # Authentication Tests
    def test_register_user_success(self):
        """Test successful user registration"""
        response = self.register_user()
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertIn('message', data)
        self.assertEqual(data['message'], 'User registered successfully')

    def test_register_user_missing_fields(self):
        """Test registration with missing fields"""
        response = self.client.post('/auth/register', json={
            'username': 'testuser'
        })
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertEqual(data['message'], 'Missing required fields')

    def test_register_duplicate_username(self):
        """Test registration with duplicate username"""
        self.register_user()
        response = self.register_user()
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertEqual(data['message'], 'Username or email already exists')

    def test_login_success(self):
        """Test successful login"""
        self.register_user()
        response = self.login_user()
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('access_token', data)

    def test_login_invalid_credentials(self):
        """Test login with invalid credentials"""
        response = self.login_user(username='nonexistent', password='wrong')
        self.assertEqual(response.status_code, 401)
        data = json.loads(response.data)
        self.assertEqual(data['message'], 'Invalid credentials')

    def test_login_wrong_password(self):
        """Test login with wrong password"""
        self.register_user()
        response = self.login_user(password='wrongpassword')
        self.assertEqual(response.status_code, 401)
        data = json.loads(response.data)
        self.assertEqual(data['message'], 'Invalid credentials')

    # Task Tests
    def test_create_task_success(self):
        """Test successful task creation"""
        self.register_user()
        login_response = self.login_user()
        token = json.loads(login_response.data)['access_token']

        response = self.client.post('/tasks', json={
            'title': 'Buy groceries',
            'description': 'Get milk and bread',
            'completed': False
        }, headers={'Authorization': f'Bearer {token}'})

        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertEqual(data['title'], 'Buy groceries')
        self.assertEqual(data['description'], 'Get milk and bread')
        self.assertFalse(data['completed'])

    def test_create_task_missing_title(self):
        """Test task creation with missing title"""
        self.register_user()
        login_response = self.login_user()
        token = json.loads(login_response.data)['access_token']

        response = self.client.post('/tasks', json={
            'description': 'No title'
        }, headers={'Authorization': f'Bearer {token}'})

        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertEqual(data['message'], 'Title is required')

    def test_create_task_unauthorized(self):
        """Test task creation without authentication"""
        response = self.client.post('/tasks', json={
            'title': 'Test task'
        })
        self.assertEqual(response.status_code, 401)

    def test_get_tasks_success(self):
        """Test retrieving all tasks"""
        self.register_user()
        login_response = self.login_user()
        token = json.loads(login_response.data)['access_token']

        # Create a task
        self.client.post('/tasks', json={
            'title': 'Task 1',
            'description': 'First task'
        }, headers={'Authorization': f'Bearer {token}'})

        response = self.client.get('/tasks', headers={'Authorization': f'Bearer {token}'})
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('tasks', data)
        self.assertIn('total', data)
        self.assertEqual(len(data['tasks']), 1)
        self.assertEqual(data['tasks'][0]['title'], 'Task 1')

    def test_get_tasks_with_pagination(self):
        """Test task retrieval with pagination"""
        self.register_user()
        login_response = self.login_user()
        token = json.loads(login_response.data)['access_token']

        # Create multiple tasks
        for i in range(15):
            self.client.post('/tasks', json={
                'title': f'Task {i}',
                'description': f'Description {i}'
            }, headers={'Authorization': f'Bearer {token}'})

        response = self.client.get('/tasks?page=1&per_page=10', headers={'Authorization': f'Bearer {token}'})
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(len(data['tasks']), 10)
        self.assertEqual(data['total'], 15)
        self.assertEqual(data['pages'], 2)

    def test_get_tasks_with_filter(self):
        """Test task retrieval with completion filter"""
        self.register_user()
        login_response = self.login_user()
        token = json.loads(login_response.data)['access_token']

        # Create completed and incomplete tasks
        self.client.post('/tasks', json={
            'title': 'Completed task',
            'completed': True
        }, headers={'Authorization': f'Bearer {token}'})

        self.client.post('/tasks', json={
            'title': 'Incomplete task',
            'completed': False
        }, headers={'Authorization': f'Bearer {token}'})

        response = self.client.get('/tasks?completed=true', headers={'Authorization': f'Bearer {token}'})
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(len(data['tasks']), 1)
        self.assertTrue(data['tasks'][0]['completed'])

    def test_get_task_by_id(self):
        """Test retrieving a specific task"""
        self.register_user()
        login_response = self.login_user()
        token = json.loads(login_response.data)['access_token']

        # Create a task
        create_response = self.client.post('/tasks', json={
            'title': 'Test task',
            'description': 'Test description'
        }, headers={'Authorization': f'Bearer {token}'})
        task_id = json.loads(create_response.data)['id']

        response = self.client.get(f'/tasks/{task_id}', headers={'Authorization': f'Bearer {token}'})
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['id'], task_id)
        self.assertEqual(data['title'], 'Test task')

    def test_get_nonexistent_task(self):
        """Test retrieving a nonexistent task"""
        self.register_user()
        login_response = self.login_user()
        token = json.loads(login_response.data)['access_token']

        response = self.client.get('/tasks/999', headers={'Authorization': f'Bearer {token}'})
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertEqual(data['message'], 'Task not found')

    def test_update_task_success(self):
        """Test successful task update"""
        self.register_user()
        login_response = self.login_user()
        token = json.loads(login_response.data)['access_token']

        # Create a task
        create_response = self.client.post('/tasks', json={
            'title': 'Original title',
            'completed': False
        }, headers={'Authorization': f'Bearer {token}'})
        task_id = json.loads(create_response.data)['id']

        # Update the task
        response = self.client.put(f'/tasks/{task_id}', json={
            'title': 'Updated title',
            'completed': True
        }, headers={'Authorization': f'Bearer {token}'})

        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['title'], 'Updated title')
        self.assertTrue(data['completed'])

    def test_update_nonexistent_task(self):
        """Test updating a nonexistent task"""
        self.register_user()
        login_response = self.login_user()
        token = json.loads(login_response.data)['access_token']

        response = self.client.put('/tasks/999', json={
            'title': 'Updated'
        }, headers={'Authorization': f'Bearer {token}'})

        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertEqual(data['message'], 'Task not found')

    def test_delete_task_success(self):
        """Test successful task deletion"""
        self.register_user()
        login_response = self.login_user()
        token = json.loads(login_response.data)['access_token']

        # Create a task
        create_response = self.client.post('/tasks', json={
            'title': 'Task to delete'
        }, headers={'Authorization': f'Bearer {token}'})
        task_id = json.loads(create_response.data)['id']

        # Delete the task
        response = self.client.delete(f'/tasks/{task_id}', headers={'Authorization': f'Bearer {token}'})
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['message'], 'Task deleted successfully')

        # Verify task is deleted
        get_response = self.client.get(f'/tasks/{task_id}', headers={'Authorization': f'Bearer {token}'})
        self.assertEqual(get_response.status_code, 404)

    def test_delete_nonexistent_task(self):
        """Test deleting a nonexistent task"""
        self.register_user()
        login_response = self.login_user()
        token = json.loads(login_response.data)['access_token']

        response = self.client.delete('/tasks/999', headers={'Authorization': f'Bearer {token}'})
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertEqual(data['message'], 'Task not found')

    def test_task_isolation_between_users(self):
        """Test that tasks are isolated between users"""
        # Register and login first user
        self.register_user(username='user1', email='user1@example.com', password='password1')
        login_response1 = self.login_user(username='user1', password='password1')
        token1 = json.loads(login_response1.data)['access_token']

        # Create task for first user
        create_response = self.client.post('/tasks', json={
            'title': 'User 1 task'
        }, headers={'Authorization': f'Bearer {token1}'})
        task_id = json.loads(create_response.data)['id']

        # Register and login second user
        self.register_user(username='user2', email='user2@example.com', password='password2')
        login_response2 = self.login_user(username='user2', password='password2')
        token2 = json.loads(login_response2.data)['access_token']

        # Try to access first user's task from second user
        response = self.client.get(f'/tasks/{task_id}', headers={'Authorization': f'Bearer {token2}'})
        self.assertEqual(response.status_code, 404)

        # Second user should not see first user's task in their list
        response = self.client.get('/tasks', headers={'Authorization': f'Bearer {token2}'})
        data = json.loads(response.data)
        self.assertEqual(data['total'], 0)


if __name__ == '__main__':
    unittest.main()

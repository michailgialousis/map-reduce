import unittest

from my_auth import my_auth, db


class TestMyAuth(unittest.TestCase):

    def setUp(self):
        self.my_auth = my_auth.test_client()
        my_auth.config['TESTING'] = True
        my_auth.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///test.db'
        with my_auth.app_context():
            db.create_all()

    def tearDown(self):
        with my_auth.app_context():
            db.session.remove()
            db.drop_all()

    def test_register(self):
        response = self.my_auth.post('/register', json={
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'testpassword'
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'registered successfully', response.data)

    def test_login(self):
        self.my_auth.post('/register', json={
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'testpassword'
        })
        response = self.my_auth.post('/login', json={
            'username': 'testuser',
            'password': 'testpassword'
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'token', response.data)

    def test_get_user(self):
        self.my_auth.post('/register', json={
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'testpassword'
        })
        login_response = self.my_auth.post('/login', json={
            'username': 'testuser',
            'password': 'testpassword'
        })
        token = login_response.json['token']
        response = self.my_auth.get('/user', headers={
            'Authorization': f'Bearer {token}'
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'username', response.data)
        self.assertIn(b'email', response.data)
        self.assertIn(b'role', response.data)

if __name__ == '__main__':
    unittest.main()
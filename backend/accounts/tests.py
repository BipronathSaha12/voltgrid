from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class AccountsAuthTests(APITestCase):
    def setUp(self):
        self.register_url = reverse('auth_register')
        self.login_url = reverse('auth_login')
        self.refresh_url = reverse('token_refresh')
        self.logout_url = reverse('auth_logout')
        self.me_url = reverse('auth_me')

        self.user_data = {
            'username': 'testuser',
            'email': 'testuser@example.com',
            'password': 'SecurePassword123!',
            'password_confirm': 'SecurePassword123!',
        }
        self.existing_user = User.objects.create_user(
            username='existinguser',
            email='existing@example.com',
            password='ExistingPassword123!'
        )
        self.other_user = User.objects.create_user(
            username='otheruser',
            email='other@example.com',
            password='OtherPassword123!'
        )

    def test_registration_success(self):
        response = self.client.post(self.register_url, self.user_data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertEqual(response.data['user']['username'], 'testuser')
        self.assertTrue(User.objects.filter(username='testuser').exists())

    def test_registration_weak_password_rejected(self):
        data = self.user_data.copy()
        data['password'] = '12345678'
        data['password_confirm'] = '12345678'
        response = self.client.post(self.register_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_registration_duplicate_username_fails(self):
        data = self.user_data.copy()
        data['username'] = 'existinguser'
        response = self.client.post(self.register_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('username', response.data)

    def test_registration_password_mismatch_fails(self):
        data = self.user_data.copy()
        data['password_confirm'] = 'DifferentPassword123!'
        response = self.client.post(self.register_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_success(self):
        response = self.client.post(self.login_url, {
            'username': 'existinguser',
            'password': 'ExistingPassword123!'
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_login_invalid_credentials_fails(self):
        response = self.client.post(self.login_url, {
            'username': 'existinguser',
            'password': 'WrongPassword123!'
        })
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_token_rotation_and_blacklist_after_rotation(self):
        login_resp = self.client.post(self.login_url, {
            'username': 'existinguser',
            'password': 'ExistingPassword123!'
        })
        old_refresh = login_resp.data['refresh']

        refresh_resp = self.client.post(self.refresh_url, {'refresh': old_refresh})
        self.assertEqual(refresh_resp.status_code, status.HTTP_200_OK)
        self.assertIn('access', refresh_resp.data)
        self.assertIn('refresh', refresh_resp.data)
        self.assertNotEqual(refresh_resp.data['refresh'], old_refresh)

        # Replaying rotated old refresh token must fail
        replay_resp = self.client.post(self.refresh_url, {'refresh': old_refresh})
        self.assertEqual(replay_resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_and_token_blacklisting(self):
        login_resp = self.client.post(self.login_url, {
            'username': 'existinguser',
            'password': 'ExistingPassword123!'
        })
        access = login_resp.data['access']
        refresh = login_resp.data['refresh']

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        logout_resp = self.client.post(self.logout_url, {'refresh': refresh})
        self.assertEqual(logout_resp.status_code, status.HTTP_200_OK)

        # Attempt to use blacklisted refresh token to obtain a new access token
        refresh_attempt = self.client.post(self.refresh_url, {'refresh': refresh})
        self.assertEqual(refresh_attempt.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_cannot_blacklist_other_users_token(self):
        other_login = self.client.post(self.login_url, {
            'username': 'otheruser',
            'password': 'OtherPassword123!'
        })
        other_refresh = other_login.data['refresh']

        self.client.force_authenticate(user=self.existing_user)
        resp = self.client.post(self.logout_url, {'refresh': other_refresh})
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_me_endpoint_requires_auth(self):
        response = self.client.get(self.me_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.existing_user)
        response = self.client.get(self.me_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['username'], 'existinguser')

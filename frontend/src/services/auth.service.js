import api from './api';

export const authService = {
  async register(data) {
    const response = await api.post('/auth/register/', data);
    return response.data;
  },

  async login(credentials) {
    const response = await api.post('/auth/login/', credentials);
    return response.data;
  },

  async logout(refreshToken) {
    try {
      const response = await api.post('/auth/logout/', { refresh: refreshToken });
      return response.data;
    } catch (e) {
      // Even if server call fails, local tokens will be cleared
      return null;
    }
  },

  async getMe() {
    const response = await api.get('/auth/me/');
    return response.data;
  },
};

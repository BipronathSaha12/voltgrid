import api from './api';

export const orderService = {
  async checkout(shippingData) {
    const response = await api.post('/orders/checkout/', shippingData);
    return response.data;
  },

  async verifySession(sessionId) {
    const response = await api.post('/orders/verify-session/', { session_id: sessionId });
    return response.data;
  },

  async cancelOrder(orderId) {
    const response = await api.post(`/orders/${orderId}/cancel/`);
    return response.data;
  },

  async getOrders(page = 1) {
    const response = await api.get('/orders/', { params: { page } });
    return response.data;
  },

  async getOrder(orderId) {
    const response = await api.get(`/orders/${orderId}/`);
    return response.data;
  },

  async recordSlipDownload(orderId) {
    const response = await api.post(`/orders/${orderId}/record-slip-download/`);
    return response.data;
  },
};

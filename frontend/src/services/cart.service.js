import api from './api';

export const cartService = {
  async getCart() {
    const response = await api.get('/cart/');
    return response.data;
  },

  async addItem(productId, quantity = 1) {
    const response = await api.post('/cart/items/', {
      product_id: productId,
      quantity,
    });
    return response.data;
  },

  async updateItem(itemId, quantity) {
    const response = await api.patch(`/cart/items/${itemId}/`, {
      quantity,
    });
    return response.data;
  },

  async removeItem(itemId) {
    const response = await api.delete(`/cart/items/${itemId}/`);
    return response.data;
  },

  async clearCart() {
    const response = await api.post('/cart/clear/');
    return response.data;
  },
};

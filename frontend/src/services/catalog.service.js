import api from './api';

export const catalogService = {
  async getCategories() {
    const response = await api.get('/categories/');
    return response.data;
  },

  async getProducts(params = {}) {
    const response = await api.get('/products/', { params });
    return response.data;
  },

  async getProductBySlug(slug) {
    const response = await api.get(`/products/${slug}/`);
    return response.data;
  },
};

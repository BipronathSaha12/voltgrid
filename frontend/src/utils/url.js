export const normalizeApiBaseUrl = (rawUrl) => {
  const trimmed = (rawUrl || 'http://localhost:8000/api').trim().replace(/\/+$/, '');
  if (!trimmed) {
    return 'http://localhost:8000/api';
  }
  return trimmed.endsWith('/api') ? trimmed : `${trimmed}/api`;
};

export const API_BASE_URL = normalizeApiBaseUrl(import.meta.env.VITE_API_BASE_URL);

export const getBackendOrigin = () => {
  return API_BASE_URL.replace(/\/api\/?$/, '');
};

export const getAdminUrl = () => {
  return `${getBackendOrigin()}/admin/`;
};

export const getProductImageUrl = (product) => {
  if (!product) return '';
  if (product.image_url) return product.image_url;
  if (product.image) {
    if (product.image.startsWith('http://') || product.image.startsWith('https://')) {
      return product.image;
    }
    return `${getBackendOrigin()}${product.image}`;
  }
  return `/assets/products/${product.slug}.jpg`;
};

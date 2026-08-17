const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';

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

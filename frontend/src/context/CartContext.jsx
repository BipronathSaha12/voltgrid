import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { cartService } from '../services/cart.service';
import { useAuth } from './AuthContext';

const CartContext = createContext(null);

export const CartProvider = ({ children }) => {
  const { isAuthenticated } = useAuth();
  const [cart, setCart] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchCart = useCallback(async () => {
    if (!isAuthenticated) {
      setCart(null);
      return;
    }
    try {
      setIsLoading(true);
      const data = await cartService.getCart();
      setCart(data);
      setError(null);
    } catch (err) {
      console.error('Failed to fetch cart:', err);
      setError('Could not load cart');
    } finally {
      setIsLoading(false);
    }
  }, [isAuthenticated]);

  useEffect(() => {
    fetchCart();
  }, [fetchCart]);

  const addToCart = async (productId, quantity = 1) => {
    if (!isAuthenticated) {
      return { success: false, requireAuth: true };
    }
    try {
      setIsLoading(true);
      const response = await cartService.addItem(productId, quantity);
      if (response.cart) {
        setCart(response.cart);
      } else {
        await fetchCart();
      }
      return { success: true, detail: response.detail };
    } catch (err) {
      const message = err.response?.data?.detail || 'Failed to add item to cart.';
      return { success: false, message };
    } finally {
      setIsLoading(false);
    }
  };

  const updateQuantity = async (itemId, quantity) => {
    try {
      setIsLoading(true);
      const response = await cartService.updateItem(itemId, quantity);
      if (response.cart) {
        setCart(response.cart);
      } else {
        await fetchCart();
      }
      return { success: true };
    } catch (err) {
      const message = err.response?.data?.detail || 'Failed to update quantity.';
      return { success: false, message };
    } finally {
      setIsLoading(false);
    }
  };

  const removeFromCart = async (itemId) => {
    try {
      setIsLoading(true);
      const response = await cartService.removeItem(itemId);
      if (response.cart) {
        setCart(response.cart);
      } else {
        await fetchCart();
      }
      return { success: true };
    } catch (err) {
      return { success: false, message: 'Failed to remove item.' };
    } finally {
      setIsLoading(false);
    }
  };

  const clearCart = async () => {
    try {
      setIsLoading(true);
      await cartService.clearCart();
      setCart({ id: null, items: [], total_items: 0, total_amount: '0.00' });
    } catch (err) {
      console.error('Failed to clear cart:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const items = cart?.items || [];
  const totalItems = cart?.total_items || 0;
  const totalAmount = cart?.total_amount || '0.00';

  return (
    <CartContext.Provider
      value={{
        cart,
        items,
        totalItems,
        totalAmount,
        isLoading,
        error,
        fetchCart,
        addToCart,
        updateQuantity,
        removeFromCart,
        clearCart,
      }}
    >
      {children}
    </CartContext.Provider>
  );
};

export const useCart = () => {
  const context = useContext(CartContext);
  if (!context) {
    throw new Error('useCart must be used within a CartProvider');
  }
  return context;
};

import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Trash2, ArrowRight, ArrowLeft, ShoppingBag, ShieldCheck, AlertCircle } from 'lucide-react';
import { useCart } from '../context/CartContext';
import { useAuth } from '../context/AuthContext';
import { getProductImageUrl } from '../utils/url';

const CartPage = () => {
  const { items, totalItems, totalAmount, updateQuantity, removeFromCart, clearCart, isLoading } = useCart();
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const [actionError, setActionError] = useState(null);

  const handleUpdateQuantity = async (itemId, nextQuantity) => {
    setActionError(null);
    const result = await updateQuantity(itemId, nextQuantity);
    if (!result.success && result.message) {
      setActionError(result.message);
    }
  };

  const handleRemoveItem = async (itemId) => {
    setActionError(null);
    const result = await removeFromCart(itemId);
    if (!result.success && result.message) {
      setActionError(result.message);
    }
  };

  if (!isAuthenticated) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-16 text-center space-y-4">
        <div className="w-12 h-12 rounded-full bg-slate-100 flex items-center justify-center mx-auto text-slate-700">
          <ShoppingBag className="w-6 h-6" />
        </div>
        <h2 className="text-xl font-bold text-slate-900">Sign in to access your persistent cart</h2>
        <p className="text-xs text-slate-600 max-w-sm mx-auto">
          VoltGrid carts are synchronized securely across all your devices with real-time inventory validation.
        </p>
        <Link
          to="/login?next=/cart"
          className="inline-flex items-center px-4 py-2 bg-slate-900 text-white rounded text-xs font-semibold hover:bg-slate-800"
        >
          Sign In
        </Link>
      </div>
    );
  }

  if (items.length === 0) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-16 text-center space-y-4">
        <div className="w-12 h-12 rounded-full bg-slate-100 flex items-center justify-center mx-auto text-slate-600">
          <ShoppingBag className="w-6 h-6" />
        </div>
        <h2 className="text-xl font-bold text-slate-900">Your cart is currently empty</h2>
        <p className="text-xs text-slate-600 max-w-sm mx-auto">
          Explore our precision hardware catalog and add gadgets to begin checkout.
        </p>
        <Link
          to="/"
          className="inline-flex items-center space-x-2 px-4 py-2 bg-slate-900 text-white rounded text-xs font-semibold hover:bg-slate-800"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>Browse Hardware Catalog</span>
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Shopping Cart</h1>
        <p className="text-xs text-slate-600 mt-1 font-mono">
          {totalItems} hardware item(s) selected for procurement
        </p>
      </div>

      {actionError && (
        <div className="p-3.5 bg-red-50 border border-red-200 rounded-lg flex items-center space-x-2 text-red-700 text-xs">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>{actionError}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 items-start">
        {/* Line Items List */}
        <div className="lg:col-span-2 space-y-4">
          <div className="bg-white border border-slate-200 rounded-xl overflow-hidden divide-y divide-slate-100 shadow-sm">
            {items.map((item) => {
              const product = item.product;
              const imageSrc = getProductImageUrl(product);

              return (
                <div key={item.id} className="p-4 sm:p-5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
                  {/* Thumbnail & Title */}
                  <div className="flex items-center space-x-4">
                    <img
                      src={imageSrc}
                      alt={product.name}
                      className="w-16 h-16 sm:w-20 sm:h-20 object-cover rounded-lg border border-slate-200 flex-shrink-0"
                      onError={(e) => {
                        e.target.onerror = null;
                        e.target.src = `/assets/products/${product.slug}.jpg`;
                      }}
                    />
                    <div>
                      <span className="text-[10px] font-semibold tracking-wider uppercase text-slate-600">
                        {product.category?.name}
                      </span>
                      <Link to={`/products/${product.slug}`}>
                        <h3 className="text-sm font-bold text-slate-900 hover:text-slate-700 line-clamp-1">
                          {product.name}
                        </h3>
                      </Link>
                      <div className="text-xs text-slate-600 font-mono mt-0.5">
                        ${parseFloat(product.price).toFixed(2)} USD
                      </div>
                    </div>
                  </div>

                  {/* Quantity Adjustment & Subtotal */}
                  <div className="flex items-center justify-between sm:justify-end w-full sm:w-auto space-x-6">
                    {/* -/+ Quantity Adjuster */}
                    <div className="flex items-center border border-slate-200 rounded-md overflow-hidden bg-slate-50">
                      <button
                        onClick={() => handleUpdateQuantity(item.id, item.quantity - 1)}
                        disabled={isLoading}
                        className="px-2.5 py-1 text-slate-600 hover:bg-slate-200 disabled:opacity-40 text-xs font-bold"
                        aria-label="Decrease quantity"
                      >
                        -
                      </button>
                      <span className="px-3 py-1 text-xs font-mono font-bold text-slate-900 bg-white">
                        {item.quantity}
                      </span>
                      <button
                        onClick={() => handleUpdateQuantity(item.id, item.quantity + 1)}
                        disabled={isLoading || item.quantity >= product.stock}
                        className="px-2.5 py-1 text-slate-600 hover:bg-slate-200 disabled:opacity-40 text-xs font-bold"
                        aria-label="Increase quantity"
                      >
                        +
                      </button>
                    </div>

                    <div className="text-right min-w-[80px]">
                      <div className="text-xs text-slate-600 font-mono text-[10px] uppercase">Subtotal</div>
                      <div className="text-sm font-bold text-slate-900 font-mono">
                        ${parseFloat(item.subtotal).toFixed(2)}
                      </div>
                    </div>

                    {/* Remove Icon */}
                    <button
                      onClick={() => handleRemoveItem(item.id)}
                      disabled={isLoading}
                      aria-label={`Remove ${product.name} from cart`}
                      className="p-1.5 text-slate-600 hover:text-red-700 disabled:opacity-40 rounded transition-colors"
                      title="Remove from cart"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="flex items-center justify-between pt-2">
            <Link
              to="/"
              className="inline-flex items-center space-x-1 text-xs font-semibold text-slate-600 hover:text-slate-900"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Continue Shopping</span>
            </Link>

            <button
              onClick={clearCart}
              className="text-xs font-semibold text-slate-600 hover:text-red-700 transition-colors"
            >
              Clear Entire Cart
            </button>
          </div>
        </div>

        {/* Sticky Order Summary Sidebar */}
        <div className="bg-white border border-slate-200 rounded-xl p-6 space-y-5 sticky top-24 shadow-sm">
          <h2 className="text-sm font-bold uppercase tracking-wider text-slate-900 border-b border-slate-100 pb-3">
            Order Summary
          </h2>

          <div className="space-y-3 text-xs">
            <div className="flex justify-between text-slate-600">
              <span>Items Total ({totalItems})</span>
              <span className="font-mono text-slate-900 font-semibold">${parseFloat(totalAmount).toFixed(2)}</span>
            </div>

            <div className="flex justify-between text-slate-600">
              <span>Standard Insured Shipping</span>
              <span className="text-teal-700 font-semibold">Complimentary</span>
            </div>

            <div className="flex justify-between text-slate-600">
              <span>Estimated Sales Tax</span>
              <span className="font-mono text-slate-900">$0.00</span>
            </div>

            <div className="pt-3 border-t border-slate-200 flex justify-between items-baseline">
              <span className="text-sm font-bold text-slate-900">Total Amount</span>
              <span className="text-xl font-bold font-mono text-slate-900">
                ${parseFloat(totalAmount).toFixed(2)} <span className="text-xs font-normal text-slate-600">USD</span>
              </span>
            </div>
          </div>

          <button
            onClick={() => navigate('/checkout')}
            disabled={isLoading || items.length === 0}
            className="w-full inline-flex items-center justify-center space-x-2 py-3 px-4 bg-slate-900 text-white rounded-lg text-xs font-bold uppercase tracking-wider hover:bg-slate-800 transition-colors shadow-sm disabled:opacity-50"
          >
            <span>Proceed to Checkout</span>
            <ArrowRight className="w-4 h-4" />
          </button>

          <div className="pt-2 text-[11px] text-slate-600 flex items-center space-x-2 border-t border-slate-100">
            <ShieldCheck className="w-4 h-4 text-teal-600 flex-shrink-0" />
            <span>Encrypted checkout powered by Stripe in sandbox mode</span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default CartPage;

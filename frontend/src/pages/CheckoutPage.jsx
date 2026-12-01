import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Shield, Lock, CreditCard, ArrowLeft, ArrowRight, AlertCircle } from 'lucide-react';
import { useCart } from '../context/CartContext';
import { useAuth } from '../context/AuthContext';
import { orderService } from '../services/order.service';

const CheckoutPage = () => {
  const { items, totalItems, totalAmount } = useCart();
  const { user } = useAuth();
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    full_name: user?.first_name ? `${user.first_name} ${user.last_name}`.trim() : (user?.username || ''),
    address: '',
    city: '',
    postal_code: '',
    phone: '',
  });

  const [errors, setErrors] = useState({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [apiError, setApiError] = useState(null);

  if (items.length === 0) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-16 text-center space-y-4">
        <p className="text-base font-bold text-slate-900">Your cart is empty</p>
        <p className="text-xs text-slate-600">Please add items to your cart before proceeding to checkout.</p>
        <Link
          to="/"
          className="inline-flex items-center px-4 py-2 bg-slate-900 text-white rounded text-xs font-semibold"
        >
          Return to Storefront
        </Link>
      </div>
    );
  }

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
    if (errors[name]) {
      setErrors((prev) => ({ ...prev, [name]: null }));
    }
  };

  const validate = () => {
    const newErrors = {};
    if (!formData.full_name.trim()) newErrors.full_name = 'Full name is required.';
    if (!formData.address.trim()) newErrors.address = 'Street address is required.';
    if (!formData.city.trim()) newErrors.city = 'City is required.';
    if (!formData.postal_code.trim()) newErrors.postal_code = 'Postal code is required.';
    if (!formData.phone.trim()) newErrors.phone = 'Phone number is required.';
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!validate()) return;

    setIsSubmitting(true);
    setApiError(null);

    try {
      const data = await orderService.checkout(formData);
      if (data.checkout_url) {
        // Redirect directly to Stripe Hosted Checkout
        window.location.href = data.checkout_url;
      } else {
        setApiError('Unable to generate checkout session. Please try again.');
        setIsSubmitting(false);
      }
    } catch (err) {
      console.error('Checkout error:', err);
      const detail = err.response?.data?.detail || 'An error occurred while creating the checkout session.';
      setApiError(detail);
      setIsSubmitting(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-200 pb-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Checkout &amp; Dispatch</h1>
          <p className="text-xs text-slate-600 font-mono mt-0.5">Secure Transaction Protocol // Stripe Checkout</p>
        </div>
        <Link to="/cart" className="inline-flex items-center text-xs font-semibold text-slate-600 hover:text-slate-900">
          <ArrowLeft className="w-3.5 h-3.5 mr-1" />
          <span>Back to Cart</span>
        </Link>
      </div>

      {apiError && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-lg flex items-start space-x-3 text-red-800 text-xs">
          <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
          <span>{apiError}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 items-start">
        {/* Shipping Form */}
        <form onSubmit={handleSubmit} className="lg:col-span-2 space-y-6">
          <div className="bg-white border border-slate-200 rounded-xl p-6 sm:p-8 space-y-5 shadow-sm">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <h2 className="text-sm font-bold uppercase tracking-wider text-slate-900">
                1. Delivery & Recipient Information
              </h2>
              <span className="text-[11px] text-slate-600 font-mono">ALL FIELDS MANDATORY</span>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Full Name / Consignee
                </label>
                <input
                  type="text"
                  name="full_name"
                  value={formData.full_name}
                  onChange={handleChange}
                  placeholder="e.g. Alexander Vance"
                  className={`w-full px-3 py-2 border rounded-lg text-xs bg-slate-50 focus:bg-white focus:ring-0 ${
                    errors.full_name ? 'border-red-500' : 'border-slate-300 focus:border-slate-900'
                  }`}
                />
                {errors.full_name && <p className="text-[11px] text-red-600 mt-1">{errors.full_name}</p>}
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Street Address
                </label>
                <input
                  type="text"
                  name="address"
                  value={formData.address}
                  onChange={handleChange}
                  placeholder="e.g. 742 Evergreen Terrace, Suite 100"
                  className={`w-full px-3 py-2 border rounded-lg text-xs bg-slate-50 focus:bg-white focus:ring-0 ${
                    errors.address ? 'border-red-500' : 'border-slate-300 focus:border-slate-900'
                  }`}
                />
                {errors.address && <p className="text-[11px] text-red-600 mt-1">{errors.address}</p>}
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    City / Municipality
                  </label>
                  <input
                    type="text"
                    name="city"
                    value={formData.city}
                    onChange={handleChange}
                    placeholder="e.g. San Francisco"
                    className={`w-full px-3 py-2 border rounded-lg text-xs bg-slate-50 focus:bg-white focus:ring-0 ${
                      errors.city ? 'border-red-500' : 'border-slate-300 focus:border-slate-900'
                    }`}
                  />
                  {errors.city && <p className="text-[11px] text-red-600 mt-1">{errors.city}</p>}
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Postal / ZIP Code
                  </label>
                  <input
                    type="text"
                    name="postal_code"
                    value={formData.postal_code}
                    onChange={handleChange}
                    placeholder="e.g. 94107"
                    className={`w-full px-3 py-2 border rounded-lg text-xs bg-slate-50 focus:bg-white focus:ring-0 ${
                      errors.postal_code ? 'border-red-500' : 'border-slate-300 focus:border-slate-900'
                    }`}
                  />
                  {errors.postal_code && <p className="text-[11px] text-red-600 mt-1">{errors.postal_code}</p>}
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Contact Phone Number
                </label>
                <input
                  type="tel"
                  name="phone"
                  value={formData.phone}
                  onChange={handleChange}
                  placeholder="e.g. +1 (555) 019-2834"
                  className={`w-full px-3 py-2 border rounded-lg text-xs bg-slate-50 focus:bg-white focus:ring-0 ${
                    errors.phone ? 'border-red-500' : 'border-slate-300 focus:border-slate-900'
                  }`}
                />
                {errors.phone && <p className="text-[11px] text-red-600 mt-1">{errors.phone}</p>}
              </div>
            </div>
          </div>

          {/* Sandbox Callout */}
          <div className="bg-slate-100 border border-slate-200 rounded-xl p-5 space-y-3">
            <div className="flex items-center space-x-2 text-slate-900 font-semibold text-xs">
              <CreditCard className="w-4 h-4 text-teal-700" />
              <span>Stripe Sandbox Test Instructions</span>
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">
              VoltGrid operates on Stripe Checkout in Test Mode. You will be redirected to the secure Stripe-hosted payment screen. Use the official test card credentials below:
            </p>
            <div className="bg-white border border-slate-200 rounded-lg p-3 font-mono text-[11px] text-slate-800 space-y-1">
              <div><strong>Card Number:</strong> 4242 4242 4242 4242</div>
              <div><strong>Expiry:</strong> Any future date (e.g. 12/30) &bull; <strong>CVC:</strong> 123 &bull; <strong>ZIP:</strong> 90210</div>
            </div>
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full inline-flex items-center justify-center space-x-2 py-3.5 px-6 bg-slate-900 text-white rounded-lg text-xs font-bold uppercase tracking-wider hover:bg-slate-800 transition-colors shadow-sm disabled:opacity-50"
          >
            <Lock className="w-4 h-4" />
            <span>{isSubmitting ? 'Securing Transaction...' : `Pay $${parseFloat(totalAmount).toFixed(2)} with Stripe`}</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </form>

        {/* Read-Only Order Summary */}
        <div className="bg-white border border-slate-200 rounded-xl p-6 space-y-5 sticky top-24 shadow-sm">
          <h2 className="text-sm font-bold uppercase tracking-wider text-slate-900 border-b border-slate-100 pb-3">
            Items in Order ({totalItems})
          </h2>

          <div className="divide-y divide-slate-100 max-h-80 overflow-y-auto pr-1">
            {items.map((item) => (
              <div key={item.id} className="py-2.5 flex items-center justify-between text-xs">
                <div className="flex items-center space-x-3 truncate pr-2">
                  <span className="font-mono text-slate-600 font-semibold">{item.quantity}x</span>
                  <span className="font-medium text-slate-800 truncate">{item.product.name}</span>
                </div>
                <span className="font-mono font-bold text-slate-900 whitespace-nowrap">
                  ${parseFloat(item.subtotal).toFixed(2)}
                </span>
              </div>
            ))}
          </div>

          <div className="border-t border-slate-200 pt-3 space-y-2 text-xs">
            <div className="flex justify-between text-slate-600">
              <span>Subtotal</span>
              <span className="font-mono font-semibold text-slate-900">${parseFloat(totalAmount).toFixed(2)}</span>
            </div>
            <div className="flex justify-between text-slate-600">
              <span>Insured Shipping</span>
              <span className="font-semibold text-teal-700">Free</span>
            </div>
            <div className="flex justify-between text-slate-600">
              <span>Taxes</span>
              <span className="font-mono text-slate-900">$0.00</span>
            </div>
            <div className="pt-2 border-t border-slate-100 flex justify-between items-baseline">
              <span className="text-sm font-bold text-slate-900">Total</span>
              <span className="text-lg font-bold font-mono text-slate-900">
                ${parseFloat(totalAmount).toFixed(2)} USD
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default CheckoutPage;

import React, { useState, useEffect, useCallback } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Trash2,
  ArrowRight,
  ArrowLeft,
  ShoppingBag,
  ShieldCheck,
  AlertCircle,
  Printer,
  Download,
  CheckCircle2,
  Clock,
  Receipt,
} from 'lucide-react';
import { useCart } from '../context/CartContext';
import { useAuth } from '../context/AuthContext';
import { orderService } from '../services/order.service';
import { getProductImageUrl, getFallbackProductImageUrl } from '../utils/url';
import { downloadPaymentSlip, printOrderPaymentSlip } from '../utils/paymentSlip';

const CartPage = () => {
  const { items, totalItems, totalAmount, updateQuantity, removeFromCart, clearCart, isLoading } = useCart();
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const [actionError, setActionError] = useState(null);

  // Client-side Cart History (Completed Purchases & Payment Slips)
  const [historyOrders, setHistoryOrders] = useState([]);
  const [isHistoryLoading, setIsHistoryLoading] = useState(false);
  const [historyPage, setHistoryPage] = useState(1);
  const [historyTotalPages, setHistoryTotalPages] = useState(1);
  const [downloadingOrderId, setDownloadingOrderId] = useState(null);

  const loadCartHistory = useCallback(async (page = 1) => {
    if (!isAuthenticated) {
      setHistoryOrders([]);
      return;
    }
    setIsHistoryLoading(true);
    try {
      const data = await orderService.getOrders(page);
      if (data.results) {
        setHistoryOrders(data.results);
        setHistoryTotalPages(Math.ceil((data.count || 0) / 12) || 1);
      } else {
        setHistoryOrders(Array.isArray(data) ? data : []);
        setHistoryTotalPages(1);
      }
    } catch (err) {
      console.error('Failed to load cart purchase history:', err);
    } finally {
      setIsHistoryLoading(false);
    }
  }, [isAuthenticated]);

  useEffect(() => {
    loadCartHistory(historyPage);
  }, [loadCartHistory, historyPage]);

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

  const handleDownloadSlip = async (order) => {
    if (downloadingOrderId === order.id) return;
    setDownloadingOrderId(order.id);
    try {
      await downloadPaymentSlip(order, (updatedOrder) => {
        setHistoryOrders((prev) =>
          prev.map((entry) => (entry.id === updatedOrder.id ? updatedOrder : entry))
        );
      });
    } finally {
      setDownloadingOrderId(null);
    }
  };

  const renderStatusBadge = (status) => {
    if (status === 'Paid') {
      return (
        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-teal-50 text-teal-800 border border-teal-200">
          <CheckCircle2 className="w-3 h-3 mr-1 text-teal-700" />
          Payment Completed
        </span>
      );
    }
    if (status === 'Refunded') {
      return (
        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-indigo-50 text-indigo-800 border border-indigo-200">
          <AlertCircle className="w-3 h-3 mr-1 text-indigo-700" />
          Refunded (Oversell)
        </span>
      );
    }
    if (status === 'Oversold Needs Refund') {
      return (
        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-red-50 text-red-800 border border-red-200">
          <AlertCircle className="w-3 h-3 mr-1 text-red-700" />
          Refund Pending Review
        </span>
      );
    }
    if (status === 'Expired') {
      return (
        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-slate-100 text-slate-700 border border-slate-300">
          <Clock className="w-3 h-3 mr-1 text-slate-600" />
          Session Expired
        </span>
      );
    }
    if (status === 'Failed') {
      return (
        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-red-50 text-red-800 border border-red-200">
          <AlertCircle className="w-3 h-3 mr-1 text-red-700" />
          Cancelled / Failed
        </span>
      );
    }
    return (
      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-amber-50 text-amber-800 border border-amber-200">
        <Clock className="w-3 h-3 mr-1 text-amber-700" />
        Pending Payment
      </span>
    );
  };

  if (!isAuthenticated) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-16 text-center space-y-4">
        <div className="w-12 h-12 rounded-full bg-slate-100 flex items-center justify-center mx-auto text-slate-700">
          <ShoppingBag className="w-6 h-6" />
        </div>
        <h1 className="text-xl font-bold text-slate-900">Sign in to access your persistent cart</h1>
        <p className="text-xs text-slate-600 max-w-sm mx-auto">
          VoltGrid carts and payment slip history are synchronized securely across all your devices with real-time inventory validation.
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

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-10">
      {/* Active Cart Section */}
      <section className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Shopping Cart</h1>
          <p className="text-xs text-slate-600 mt-1 font-mono">
            {items.length > 0
              ? `${totalItems} hardware item(s) selected for procurement`
              : 'No pending items in your active cart'}
          </p>
        </div>

        {actionError && (
          <div className="p-3.5 bg-red-50 border border-red-200 rounded-lg flex items-center space-x-2 text-red-700 text-xs">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <span>{actionError}</span>
          </div>
        )}

        {items.length === 0 ? (
          <div className="bg-white border border-slate-200 rounded-xl p-8 text-center space-y-3 shadow-sm">
            <div className="w-11 h-11 rounded-full bg-slate-100 flex items-center justify-center mx-auto text-slate-700">
              <ShoppingBag className="w-5 h-5" />
            </div>
            <h2 className="text-lg font-bold text-slate-900">Your active cart is empty</h2>
            <p className="text-xs text-slate-600 max-w-md mx-auto">
              Add hardware items from the storefront to start a new order, or review your completed payments and download payment slips below.
            </p>
            <div className="pt-1">
              <Link
                to="/"
                className="inline-flex items-center space-x-2 px-4 py-2 bg-slate-900 text-white rounded-lg text-xs font-semibold hover:bg-slate-800"
              >
                <ArrowLeft className="w-3.5 h-3.5" />
                <span>Browse Hardware Catalog</span>
              </Link>
            </div>
          </div>
        ) : (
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
                            e.target.src = getFallbackProductImageUrl(product);
                          }}
                        />
                        <div>
                          <span className="text-[10px] font-semibold tracking-wider uppercase text-slate-600">
                            {product.category?.name}
                          </span>
                          <Link to={`/products/${product.slug}`}>
                            <h2 className="text-sm font-bold text-slate-900 hover:text-slate-700 line-clamp-1">
                              {product.name}
                            </h2>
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
                          <div className="text-slate-600 font-mono text-[10px] uppercase">Subtotal</div>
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
                <ShieldCheck className="w-4 h-4 text-teal-700 flex-shrink-0" />
                <span>Encrypted checkout powered by Stripe</span>
              </div>
            </div>
          </div>
        )}
      </section>

      {/* Cart Purchase History & Payment Slips Section */}
      <section className="space-y-4 pt-6 border-t border-slate-200">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div className="flex items-center space-x-2">
            <Receipt className="w-5 h-5 text-slate-800" />
            <div>
              <h2 className="text-lg font-bold text-slate-900 tracking-tight">
                Cart History &amp; Completed Payments
              </h2>
              <p className="text-xs text-slate-600">
                Verified purchases checked out from your cart with printable and downloadable payment slips.
              </p>
            </div>
          </div>
          <Link
            to="/orders"
            className="text-xs font-semibold text-teal-700 hover:text-teal-800 hover:underline"
          >
            View Full Order Ledger &rarr;
          </Link>
        </div>

        {isHistoryLoading ? (
          <div className="bg-white border border-slate-200 rounded-xl p-8 text-center space-y-3">
            <div className="w-6 h-6 border-2 border-slate-900 border-t-transparent rounded-full animate-spin mx-auto"></div>
            <p className="text-xs font-mono text-slate-600">Loading cart payment history...</p>
          </div>
        ) : historyOrders.length === 0 ? (
          <div className="bg-white border border-slate-200 rounded-xl p-8 text-center space-y-2 shadow-sm">
            <p className="text-sm font-semibold text-slate-900">No completed cart purchases yet</p>
            <p className="text-xs text-slate-600">
              Once you complete checkout for products in your cart, your payment status and downloadable payment slips will appear here automatically.
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            {historyOrders.map((order) => (
              <div
                key={order.id}
                className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm"
              >
                <div className="p-4 sm:px-5 bg-slate-50/70 border-b border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-xs font-mono font-bold text-slate-900">
                        Order #{String(order.id).slice(0, 8).toUpperCase()}
                      </span>
                      {renderStatusBadge(order.payment_status)}
                      {order.receipt_downloaded_at && (
                        <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-semibold bg-slate-100 text-slate-700 border border-slate-300">
                          Slip Downloaded ({new Date(order.receipt_downloaded_at).toLocaleDateString()})
                        </span>
                      )}
                    </div>
                    <p className="text-[11px] font-mono text-slate-600">
                      {new Date(order.created_at).toLocaleString('en-US')} &bull; Recipient: {order.full_name}
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-bold font-mono text-slate-900 mr-2">
                      ${parseFloat(order.total_amount).toFixed(2)} USD
                    </span>
                    <button
                      type="button"
                      onClick={() => printOrderPaymentSlip(order)}
                      aria-label={`Print payment slip for order ${String(order.id).slice(0, 8)}`}
                      className="inline-flex items-center space-x-1.5 px-3 py-1.5 bg-white border border-slate-300 text-slate-800 rounded-lg text-xs font-semibold hover:bg-slate-50 transition-colors"
                    >
                      <Printer className="w-3.5 h-3.5" />
                      <span>Print Slip</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDownloadSlip(order)}
                      disabled={downloadingOrderId === order.id}
                      aria-label={`Download payment slip for order ${String(order.id).slice(0, 8)}`}
                      className="inline-flex items-center space-x-1.5 px-3 py-1.5 bg-teal-700 text-white rounded-lg text-xs font-semibold hover:bg-teal-800 disabled:opacity-60 transition-colors"
                    >
                      <Download className="w-3.5 h-3.5" />
                      <span>{downloadingOrderId === order.id ? 'Saving...' : 'Download Slip'}</span>
                    </button>
                  </div>
                </div>

                {/* Purchased Product Summary */}
                <div className="p-4 sm:px-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="space-y-1.5 text-xs">
                    {order.items?.map((item) => (
                      <div key={item.id} className="flex items-center space-x-2 text-slate-700">
                        <span className="font-mono font-semibold text-slate-600">{item.quantity}x</span>
                        {item.product_slug ? (
                          <Link
                            to={`/products/${item.product_slug}`}
                            className="font-semibold text-slate-900 hover:text-teal-700 hover:underline"
                          >
                            {item.product_name}
                          </Link>
                        ) : (
                          <span className="font-semibold text-slate-900">{item.product_name}</span>
                        )}
                        <span className="font-mono text-slate-600">
                          (${parseFloat(item.subtotal).toFixed(2)})
                        </span>
                      </div>
                    ))}
                  </div>

                  <Link
                    to={`/orders/${order.id}`}
                    className="inline-flex items-center space-x-1 text-xs font-semibold text-slate-700 hover:text-slate-900 flex-shrink-0"
                  >
                    <span>Invoice Details</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                </div>
              </div>
            ))}

            {historyTotalPages > 1 && (
              <div className="pt-2 flex items-center justify-center space-x-2">
                <button
                  type="button"
                  onClick={() => setHistoryPage((p) => Math.max(1, p - 1))}
                  disabled={historyPage === 1}
                  className="px-3 py-1.5 rounded border border-slate-200 text-xs font-semibold bg-white disabled:opacity-40 hover:bg-slate-50"
                >
                  Previous
                </button>
                <span className="text-xs font-mono text-slate-600 px-3">
                  Page {historyPage} of {historyTotalPages}
                </span>
                <button
                  type="button"
                  onClick={() => setHistoryPage((p) => Math.min(historyTotalPages, p + 1))}
                  disabled={historyPage === historyTotalPages}
                  className="px-3 py-1.5 rounded border border-slate-200 text-xs font-semibold bg-white disabled:opacity-40 hover:bg-slate-50"
                >
                  Next
                </button>
              </div>
            )}
          </div>
        )}
      </section>
    </div>
  );
};

export default CartPage;

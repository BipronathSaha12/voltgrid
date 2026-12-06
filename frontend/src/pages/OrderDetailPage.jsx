import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, AlertCircle, Clock, ShieldCheck, Printer, Download } from 'lucide-react';
import { orderService } from '../services/order.service';
import { downloadPaymentSlip } from '../utils/paymentSlip';

const OrderDetailPage = () => {
  const { id } = useParams();
  const [order, setOrder] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isDownloadingSlip, setIsDownloadingSlip] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    const loadOrder = async () => {
      try {
        const data = await orderService.getOrder(id);
        setOrder(data);
      } catch (err) {
        console.error('Failed to load order:', err);
        setError('Order could not be loaded or unauthorized.');
      } finally {
        setIsLoading(false);
      }
    };
    loadOrder();
  }, [id]);

  if (isLoading) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-20 text-center space-y-4">
        <div className="w-8 h-8 border-2 border-slate-900 border-t-transparent rounded-full animate-spin mx-auto"></div>
        <p className="text-xs text-slate-600 font-mono">Retrieving order invoice snapshot...</p>
      </div>
    );
  }

  if (error || !order) {
    return (
      <div className="max-w-xl mx-auto px-4 py-16 text-center space-y-4">
        <p className="text-base font-bold text-slate-900">Order Not Found</p>
        <p className="text-xs text-slate-600">{error || 'Unable to retrieve order details.'}</p>
        <Link
          to="/orders"
          className="inline-flex items-center px-4 py-2 bg-slate-900 text-white rounded text-xs font-semibold"
        >
          Return to Orders
        </Link>
      </div>
    );
  }

  const getStatusBadge = (status) => {
    switch (status) {
      case 'Paid':
        return (
          <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-bold bg-teal-50 text-teal-800 border border-teal-200">
            <CheckCircle2 className="w-3.5 h-3.5 mr-1 text-teal-600" />
            PAID & VERIFIED
          </span>
        );
      case 'Refunded':
        return (
          <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-bold bg-indigo-50 text-indigo-800 border border-indigo-200">
            <AlertCircle className="w-3.5 h-3.5 mr-1 text-indigo-600" />
            REFUNDED (OVERSELL)
          </span>
        );
      case 'Oversold Needs Refund':
        return (
          <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-bold bg-red-50 text-red-800 border border-red-200">
            <AlertCircle className="w-3.5 h-3.5 mr-1 text-red-600" />
            REFUND PENDING REVIEW
          </span>
        );
      case 'Expired':
        return (
          <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-bold bg-slate-100 text-slate-700 border border-slate-300">
            <Clock className="w-3.5 h-3.5 mr-1 text-slate-600" />
            SESSION EXPIRED
          </span>
        );
      case 'Failed':
        return (
          <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-bold bg-red-50 text-red-800 border border-red-200">
            <AlertCircle className="w-3.5 h-3.5 mr-1 text-red-600" />
            FAILED / CANCELLED
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-bold bg-amber-50 text-amber-800 border border-amber-200">
            <Clock className="w-3.5 h-3.5 mr-1 text-amber-600" />
            PENDING PAYMENT
          </span>
        );
    }
  };

  const handleDownloadSlip = async () => {
    if (!order || isDownloadingSlip) return;
    setIsDownloadingSlip(true);
    try {
      await downloadPaymentSlip(order, (updatedOrder) => setOrder(updatedOrder));
    } finally {
      setIsDownloadingSlip(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border-b border-slate-200 pb-4">
        <div>
          <Link to="/orders" className="inline-flex items-center space-x-1 text-xs text-slate-600 hover:text-slate-900 mb-1 print:hidden">
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Back to All Orders</span>
          </Link>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Order Invoice &amp; Payment Slip
          </h1>
          <p className="text-xs font-mono text-slate-600 mt-0.5">UUID: {order.id}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {getStatusBadge(order.payment_status)}
          <button
            type="button"
            onClick={() => window.print()}
            aria-label="Print payment slip"
            className="px-3 py-1.5 border border-slate-300 rounded-lg text-slate-700 hover:text-slate-900 hover:bg-slate-50 text-xs font-semibold inline-flex items-center space-x-1.5 print:hidden"
          >
            <Printer className="w-3.5 h-3.5" />
            <span>Print Slip</span>
          </button>
          <button
            type="button"
            onClick={handleDownloadSlip}
            disabled={isDownloadingSlip}
            aria-label="Download payment slip"
            className="px-3 py-1.5 bg-teal-700 text-white rounded-lg hover:bg-teal-800 disabled:opacity-60 text-xs font-semibold inline-flex items-center space-x-1.5 print:hidden"
          >
            <Download className="w-3.5 h-3.5" />
            <span>{isDownloadingSlip ? 'Saving...' : 'Download Slip'}</span>
          </button>
        </div>
      </div>

      {/* Main Order Card */}
      <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm divide-y divide-slate-100 print:border-0 print:shadow-none">
        {/* Metadata Grid */}
        <div className="p-6 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 text-xs bg-slate-50/60 font-mono">
          <div>
            <span className="text-slate-600 uppercase tracking-wider block mb-1">Date Created</span>
            <span className="text-slate-900 font-semibold">
              {new Date(order.created_at).toLocaleString('en-US')}
            </span>
          </div>
          <div>
            <span className="text-slate-600 uppercase tracking-wider block mb-1">Payment Reference</span>
            <span className="text-slate-900 font-semibold truncate block">
              {order.payment_reference || order.stripe_checkout_session_id || 'N/A'}
            </span>
          </div>
          <div>
            <span className="text-slate-600 uppercase tracking-wider block mb-1">Account Holder</span>
            <span className="text-slate-900 font-semibold">
              {order.user?.username} ({order.user?.email})
            </span>
          </div>
          <div>
            <span className="text-slate-600 uppercase tracking-wider block mb-1">Payment Slip Record</span>
            <span className={order.receipt_downloaded_at ? 'text-teal-700 font-semibold' : 'text-slate-600'}>
              {order.receipt_downloaded_at
                ? `Downloaded ${new Date(order.receipt_downloaded_at).toLocaleString('en-US')}`
                : 'Available for download'}
            </span>
          </div>
        </div>

        {/* Shipping Recipient Info */}
        <div className="p-6 text-xs space-y-2">
          <h2 className="font-bold uppercase tracking-wider text-slate-900 text-xs mb-3">
            Shipping & Consignee Details
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-slate-700">
            <div>
              <p className="font-semibold text-slate-900">{order.full_name}</p>
              <p className="text-slate-600">{order.address}</p>
              <p className="text-slate-600">
                {order.city}, {order.postal_code}
              </p>
            </div>
            <div>
              <p className="text-slate-600">Contact Telephone:</p>
              <p className="font-mono text-slate-900 font-semibold">{order.phone}</p>
            </div>
          </div>
        </div>

        {/* Itemized Line Items Table */}
        <div className="p-6 space-y-4">
          <h2 className="font-bold uppercase tracking-wider text-slate-900 text-xs">
            Procured Line Items Snapshot
          </h2>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 font-mono text-[11px] uppercase">
                <tr>
                  <th className="py-2.5 px-3">Item Name</th>
                  <th className="py-2.5 px-3 text-center">Quantity</th>
                  <th className="py-2.5 px-3 text-right">Unit Price</th>
                  <th className="py-2.5 px-3 text-right">Subtotal</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {order.items.map((item) => (
                  <tr key={item.id}>
                    <td className="py-3 px-3 font-semibold text-slate-900">
                      {item.product_slug ? (
                        <Link to={`/products/${item.product_slug}`} className="hover:text-teal-700 hover:underline">
                          {item.product_name}
                        </Link>
                      ) : (
                        item.product_name
                      )}
                    </td>
                    <td className="py-3 px-3 text-center font-mono text-slate-700">
                      {item.quantity}
                    </td>
                    <td className="py-3 px-3 text-right font-mono text-slate-600">
                      ${parseFloat(item.unit_price).toFixed(2)}
                    </td>
                    <td className="py-3 px-3 text-right font-mono font-bold text-slate-900">
                      ${parseFloat(item.subtotal).toFixed(2)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Totals */}
          <div className="pt-4 border-t border-slate-200 flex flex-col items-end space-y-1 text-xs">
            <div className="flex justify-between w-48 text-slate-600">
              <span>Subtotal:</span>
              <span className="font-mono">${parseFloat(order.total_amount).toFixed(2)}</span>
            </div>
            <div className="flex justify-between w-48 text-slate-600">
              <span>Shipping:</span>
              <span className="font-semibold text-teal-700">Free</span>
            </div>
            <div className="flex justify-between w-48 text-slate-900 font-bold text-sm pt-2 border-t border-slate-100">
              <span>Final Total:</span>
              <span className="font-mono">${parseFloat(order.total_amount).toFixed(2)} USD</span>
            </div>
          </div>
        </div>
      </div>

      <div className="flex items-center justify-between text-xs text-slate-600 pt-2 font-mono">
        <div className="flex items-center space-x-2">
          <ShieldCheck className="w-4 h-4 text-teal-600" />
          <span>Immutable Ledger Record Generated by VoltGrid Backend</span>
        </div>
        <span>Status: {order.payment_status.toUpperCase()}</span>
      </div>
    </div>
  );
};

export default OrderDetailPage;

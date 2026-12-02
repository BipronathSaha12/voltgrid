import React, { useEffect, useState, useRef } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import { CheckCircle2, Package, ArrowRight, ShieldCheck, AlertCircle, Printer, Download } from 'lucide-react';
import { orderService } from '../services/order.service';
import { useCart } from '../context/CartContext';
import { downloadPaymentSlip } from '../utils/paymentSlip';

const PaymentSuccessPage = () => {
  const [searchParams] = useSearchParams();
  const sessionId = searchParams.get('session_id');
  const { fetchCart } = useCart();
  const verifiedRef = useRef(false);

  const [order, setOrder] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isDownloadingSlip, setIsDownloadingSlip] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (verifiedRef.current) return;
    verifiedRef.current = true;

    const verify = async () => {
      if (!sessionId) {
        setError('Missing Stripe session identifier.');
        setIsLoading(false);
        return;
      }

      try {
        const response = await orderService.verifySession(sessionId);
        setOrder(response.order);
        // Refresh cart to ensure cart UI synchronizes with backend empty cart
        await fetchCart();
      } catch (err) {
        console.error('Session verification error:', err);
        setError(err.response?.data?.detail || 'Failed to verify payment status with Stripe.');
      } finally {
        setIsLoading(false);
      }
    };

    verify();
  }, [sessionId, fetchCart]);

  if (isLoading) {
    return (
      <div className="max-w-xl mx-auto px-4 py-20 text-center space-y-4">
        <div className="w-10 h-10 border-2 border-slate-900 border-t-transparent rounded-full animate-spin mx-auto"></div>
        <h2 className="text-base font-bold text-slate-900">Verifying Payment Confirmation...</h2>
        <p className="text-xs text-slate-600 font-mono">Querying Stripe API and reserving inventory units</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="max-w-xl mx-auto px-4 py-16 text-center space-y-4">
        <div className="w-12 h-12 bg-red-100 text-red-700 rounded-full flex items-center justify-center mx-auto">
          <AlertCircle className="w-6 h-6" />
        </div>
        <h2 className="text-xl font-bold text-slate-900">Payment Verification Issue</h2>
        <p className="text-xs text-slate-600 leading-relaxed">{error}</p>
        <div className="pt-2">
          <Link
            to="/orders"
            className="inline-flex items-center px-4 py-2 bg-slate-900 text-white rounded text-xs font-semibold"
          >
            Check Order History
          </Link>
        </div>
      </div>
    );
  }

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
    <div className="max-w-2xl mx-auto px-4 sm:px-6 py-12 space-y-6">
      <div className="bg-white border border-slate-200 rounded-xl p-8 text-center space-y-4 shadow-sm print:border-0 print:shadow-none">
        <div className="w-14 h-14 bg-teal-50 text-teal-700 border border-teal-200 rounded-full flex items-center justify-center mx-auto">
          <CheckCircle2 className="w-8 h-8" />
        </div>

        <div>
          <span className="text-[11px] font-mono font-semibold uppercase tracking-wider text-teal-700 bg-teal-50 px-2.5 py-1 rounded-full border border-teal-200">
            Payment Confirmed &amp; Verified
          </span>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight mt-3">
            Thank you for your order!
          </h1>
          <p className="text-xs text-slate-600 mt-1">
            Your transaction has been fulfilled. Print or download your official payment slip below — it also stays available in your Cart History.
          </p>
        </div>

        {/* Order Details Card */}
        {order && (
          <div className="bg-slate-50 border border-slate-200 rounded-lg p-5 text-left text-xs space-y-3 font-mono">
            <div className="flex justify-between gap-2 border-b border-slate-200 pb-2">
              <span className="text-slate-600">Order Reference ID:</span>
              <span className="font-bold text-slate-900 break-all text-right">{order.id}</span>
            </div>
            <div className="flex justify-between gap-2 border-b border-slate-200 pb-2">
              <span className="text-slate-600">Total Settled:</span>
              <span className="font-bold text-slate-900">${parseFloat(order.total_amount).toFixed(2)} USD</span>
            </div>
            <div className="flex justify-between gap-2 border-b border-slate-200 pb-2">
              <span className="text-slate-600">Payment Status:</span>
              <span className="font-bold text-teal-700 uppercase">
                {order.payment_status === 'Paid' ? 'Payment Completed' : order.payment_status}
              </span>
            </div>
            {order.payment_reference && (
              <div className="flex justify-between gap-2 border-b border-slate-200 pb-2">
                <span className="text-slate-600">Stripe Payment Ref:</span>
                <span className="text-slate-900 break-all text-right">{order.payment_reference}</span>
              </div>
            )}
            <div className="flex justify-between gap-2 border-b border-slate-200 pb-2">
              <span className="text-slate-600">Delivery Recipient:</span>
              <span className="text-slate-900 text-right">{order.full_name} ({order.city})</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-slate-600">Payment Slip Status:</span>
              <span className={order.receipt_downloaded_at ? 'font-bold text-teal-700 text-right' : 'text-slate-600 text-right'}>
                {order.receipt_downloaded_at
                  ? `Slip Downloaded (${new Date(order.receipt_downloaded_at).toLocaleString()})`
                  : 'Ready for print or download'}
              </span>
            </div>

            {order.items?.length > 0 && (
              <div className="pt-2 border-t border-slate-200 space-y-1.5">
                <div className="text-[11px] font-bold uppercase tracking-wider text-slate-700">
                  Purchased Items
                </div>
                {order.items.map((item) => (
                  <div key={item.id} className="flex justify-between gap-3 text-[11px] text-slate-700">
                    <span className="truncate">{item.quantity}x {item.product_name}</span>
                    <span className="font-bold text-slate-900 flex-shrink-0">${parseFloat(item.subtotal).toFixed(2)}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {order && (
          <div className="pt-2 flex flex-wrap items-center justify-center gap-3 print:hidden">
            <button
              type="button"
              onClick={() => window.print()}
              className="w-full sm:w-auto inline-flex items-center justify-center space-x-2 px-5 py-2.5 bg-white border border-slate-300 text-slate-800 rounded-lg text-xs font-semibold hover:bg-slate-50 transition-colors"
            >
              <Printer className="w-4 h-4" />
              <span>Print Payment Slip</span>
            </button>
            <button
              type="button"
              onClick={handleDownloadSlip}
              disabled={isDownloadingSlip}
              className="w-full sm:w-auto inline-flex items-center justify-center space-x-2 px-5 py-2.5 bg-teal-700 text-white rounded-lg text-xs font-semibold hover:bg-teal-800 disabled:opacity-60 transition-colors"
            >
              <Download className="w-4 h-4" />
              <span>{isDownloadingSlip ? 'Saving Slip...' : 'Download Payment Slip'}</span>
            </button>
          </div>
        )}

        <div className="pt-2 flex flex-col sm:flex-row items-center justify-center gap-3 print:hidden">
          {order && (
            <Link
              to={`/orders/${order.id}`}
              className="w-full sm:w-auto inline-flex items-center justify-center space-x-2 px-5 py-2.5 bg-slate-900 text-white rounded-lg text-xs font-semibold hover:bg-slate-800 transition-colors"
            >
              <Package className="w-4 h-4" />
              <span>View Order Invoice</span>
            </Link>
          )}
          <Link
            to="/cart"
            className="w-full sm:w-auto inline-flex items-center justify-center space-x-1.5 px-5 py-2.5 bg-white border border-slate-200 text-slate-700 rounded-lg text-xs font-semibold hover:bg-slate-50 transition-colors"
          >
            <span>Open Cart History</span>
          </Link>
          <Link
            to="/"
            className="w-full sm:w-auto inline-flex items-center justify-center space-x-1.5 px-5 py-2.5 bg-white border border-slate-200 text-slate-700 rounded-lg text-xs font-semibold hover:bg-slate-50 transition-colors"
          >
            <span>Return to Catalog</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        <div className="pt-4 border-t border-slate-100 flex items-center justify-center space-x-2 text-[11px] text-slate-600">
          <ShieldCheck className="w-3.5 h-3.5 text-teal-700" />
          <span>Payment verified and inventory reserved for dispatch</span>
        </div>
      </div>
    </div>
  );
};

export default PaymentSuccessPage;

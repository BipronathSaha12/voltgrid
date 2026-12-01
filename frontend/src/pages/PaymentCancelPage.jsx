import React, { useEffect } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import { XCircle, ShoppingBag, ArrowLeft, RefreshCw } from 'lucide-react';
import { orderService } from '../services/order.service';

const PaymentCancelPage = () => {
  const [searchParams] = useSearchParams();
  const orderId = searchParams.get('order_id');

  useEffect(() => {
    // Optionally trigger backend order cancellation if order_id is provided
    if (orderId) {
      orderService.cancelOrder(orderId).catch(() => {
        // Silent catch: order may already be expired or marked Failed
      });
    }
  }, [orderId]);

  return (
    <div className="max-w-xl mx-auto px-4 py-16 text-center space-y-6">
      <div className="bg-white border border-slate-200 rounded-xl p-8 space-y-4 shadow-sm">
        <div className="w-14 h-14 bg-amber-50 text-amber-700 border border-amber-200 rounded-full flex items-center justify-center mx-auto">
          <XCircle className="w-8 h-8" />
        </div>

        <div>
          <span className="text-[11px] font-mono font-semibold uppercase tracking-wider text-amber-700 bg-amber-50 px-2.5 py-1 rounded-full border border-amber-200">
            Transaction Aborted
          </span>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight mt-3">
            Payment Cancelled
          </h1>
          <p className="text-xs text-slate-600 mt-1 max-w-sm mx-auto leading-relaxed">
            The checkout session was cancelled. No charges were made, and your selected items remain safely in your cart without any stock deduction.
          </p>
        </div>

        {orderId && (
          <p className="text-[11px] font-mono text-slate-600">
            Pending Order Reference: {orderId}
          </p>
        )}

        <div className="pt-4 flex flex-col sm:flex-row items-center justify-center gap-3">
          <Link
            to="/cart"
            className="w-full sm:w-auto inline-flex items-center justify-center space-x-2 px-5 py-2.5 bg-slate-900 text-white rounded-lg text-xs font-semibold hover:bg-slate-800 transition-colors"
          >
            <ShoppingBag className="w-4 h-4" />
            <span>Return to Cart</span>
          </Link>
          <Link
            to="/"
            className="w-full sm:w-auto inline-flex items-center justify-center space-x-1.5 px-5 py-2.5 bg-white border border-slate-200 text-slate-700 rounded-lg text-xs font-semibold hover:bg-slate-50 transition-colors"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Browse Products</span>
          </Link>
        </div>
      </div>
    </div>
  );
};

export default PaymentCancelPage;

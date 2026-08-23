import React from 'react';
import { ShieldCheck, Lock, CreditCard, RefreshCw, Cpu } from 'lucide-react';

const Footer = () => {
  return (
    <footer className="bg-white border-t border-slate-200 mt-auto">
      {/* Institutional Assurance Bar */}
      <div className="border-b border-slate-100 bg-slate-50/70">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-xs text-slate-600">
            <div className="flex items-center space-x-2">
              <ShieldCheck className="w-4 h-4 text-teal-600 flex-shrink-0" />
              <span>Verified Hardware Specs</span>
            </div>
            <div className="flex items-center space-x-2">
              <Lock className="w-4 h-4 text-teal-600 flex-shrink-0" />
              <span>Stripe 256-bit Encrypted Checkout</span>
            </div>
            <div className="flex items-center space-x-2">
              <RefreshCw className="w-4 h-4 text-teal-600 flex-shrink-0" />
              <span>Live Real-Time Inventory Locks</span>
            </div>
            <div className="flex items-center space-x-2">
              <CreditCard className="w-4 h-4 text-teal-600 flex-shrink-0" />
              <span>Sandbox Test Mode (4242..)</span>
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center space-x-2">
            <div className="w-6 h-6 rounded bg-slate-900 flex items-center justify-center text-white">
              <Cpu className="w-4 h-4 text-teal-400" />
            </div>
            <span className="font-bold text-sm tracking-tight text-slate-900">
              VOLTGRID SYSTEMS
            </span>
            <span className="text-xs text-slate-400 border-l border-slate-200 pl-2">
              Single-Vendor Electronics Storefront
            </span>
          </div>

          <div className="text-xs text-slate-400 flex items-center space-x-6">
            <span>Server: PostgreSQL + DRF</span>
            <span>Payments: Stripe Checkout</span>
            <span>&copy; {new Date().getFullYear()} VoltGrid Inc. All rights reserved.</span>
          </div>
        </div>
      </div>
    </footer>
  );
};

export default Footer;

import React from 'react';
import { Link } from 'react-router-dom';
import { Cpu } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

const CATEGORY_LINKS = [
  { label: 'Smartwatches & Wearables', slug: 'smartwatches-wearables' },
  { label: 'Headsets & Audio', slug: 'headsets-audio' },
  { label: 'Keyboards & Input', slug: 'keyboards-input' },
  { label: 'Power & Charging', slug: 'power-charging' },
  { label: 'Accessories', slug: 'accessories' },
];

const Footer = () => {
  const { isAuthenticated } = useAuth();
  const scrollToTop = () => window.scrollTo({ top: 0, behavior: 'smooth' });

  return (
    <footer className="bg-white border-t border-slate-200 mt-auto print:hidden">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-8">
          {/* Brand Summary */}
          <div className="md:col-span-5 space-y-3">
            <Link to="/" onClick={scrollToTop} className="inline-flex items-center space-x-2.5">
              <div className="w-7 h-7 rounded bg-slate-900 flex items-center justify-center text-white">
                <Cpu className="w-4 h-4 text-teal-400" />
              </div>
              <div className="flex flex-col">
                <span className="font-bold text-sm tracking-tight text-slate-900 uppercase">
                  Volt<span className="text-teal-700">Grid</span>
                </span>
                <span className="text-[9px] tracking-widest text-slate-600 uppercase -mt-1 font-mono">
                  Hardware Systems
                </span>
              </div>
            </Link>
            <p className="text-xs text-slate-600 leading-relaxed max-w-sm">
              Precision electronics, audio equipment, power hardware, and desk essentials built for everyday reliability.
            </p>
            <p className="text-xs text-slate-600 font-mono">
              Customer Support: support@voltgrid.store
            </p>
          </div>

          {/* Categories */}
          <div className="md:col-span-4 space-y-3">
            <h2 className="text-[11px] font-bold uppercase tracking-wider text-slate-900">
              Categories
            </h2>
            <ul className="space-y-2 text-xs text-slate-600">
              {CATEGORY_LINKS.map((cat) => (
                <li key={cat.slug}>
                  <Link
                    to={`/?category=${cat.slug}`}
                    onClick={scrollToTop}
                    className="hover:text-slate-900 hover:underline transition-colors"
                  >
                    {cat.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Store & Account */}
          <div className="md:col-span-3 space-y-3">
            <h2 className="text-[11px] font-bold uppercase tracking-wider text-slate-900">
              Storefront &amp; Account
            </h2>
            <ul className="space-y-2 text-xs text-slate-600">
              <li>
                <Link to="/" onClick={scrollToTop} className="hover:text-slate-900 hover:underline transition-colors">
                  All Products
                </Link>
              </li>
              <li>
                <Link to="/cart" className="hover:text-slate-900 hover:underline transition-colors">
                  Shopping Cart
                </Link>
              </li>
              {isAuthenticated ? (
                <li>
                  <Link to="/orders" className="hover:text-slate-900 hover:underline transition-colors">
                    Order History
                  </Link>
                </li>
              ) : (
                <>
                  <li>
                    <Link to="/login" className="hover:text-slate-900 hover:underline transition-colors">
                      Sign In
                    </Link>
                  </li>
                  <li>
                    <Link to="/register" className="hover:text-slate-900 hover:underline transition-colors">
                      Create Account
                    </Link>
                  </li>
                </>
              )}
            </ul>
          </div>
        </div>

        <div className="mt-8 pt-6 border-t border-slate-100 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-600">
          <span>&copy; {new Date().getFullYear()} VoltGrid Systems Inc. All rights reserved.</span>
          <div className="flex items-center space-x-4 text-[11px]">
            <span>USD Currency</span>
            <span aria-hidden="true">&bull;</span>
            <span>2-Year Hardware Warranty</span>
          </div>
        </div>
      </div>
    </footer>
  );
};

export default Footer;

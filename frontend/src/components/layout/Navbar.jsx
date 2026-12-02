import React, { useState, useEffect, useRef } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { ShoppingBag, User, LogOut, Package, Shield, Menu, X, Cpu } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useCart } from '../../context/CartContext';
import { getAdminUrl } from '../../utils/url';

const Navbar = () => {
  const { user, isAuthenticated, logout } = useAuth();
  const { totalItems } = useCart();
  const navigate = useNavigate();
  const location = useLocation();

  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const [isUserDropdownOpen, setIsUserDropdownOpen] = useState(false);
  const dropdownRef = useRef(null);

  useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setIsUserDropdownOpen(false);
      }
    };
    const handleEscape = (event) => {
      if (event.key === 'Escape') {
        setIsUserDropdownOpen(false);
        setIsMenuOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    document.addEventListener('keydown', handleEscape);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleEscape);
    };
  }, []);

  const handleLogout = async () => {
    await logout();
    setIsUserDropdownOpen(false);
    navigate('/');
  };

  return (
    <header className="sticky top-0 z-50 bg-white/95 backdrop-blur-md border-b border-slate-200 print:hidden">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Logo & Brand */}
          <div className="flex items-center space-x-6">
            <Link to="/" className="flex items-center space-x-2.5 group">
              <div className="w-8 h-8 rounded bg-slate-900 flex items-center justify-center text-white font-bold tracking-tighter">
                <Cpu className="w-5 h-5 text-teal-400" />
              </div>
              <div className="flex flex-col">
                <span className="text-base font-bold tracking-tight text-slate-900 uppercase">
                  Volt<span className="text-teal-700">Grid</span>
                </span>
                <span className="text-[9px] tracking-widest text-slate-600 uppercase -mt-1 font-mono">
                  Hardware Systems
                </span>
              </div>
            </Link>

            <nav className="hidden md:flex items-center space-x-1">
              <Link
                to="/"
                className={`px-3 py-1.5 rounded-md text-xs font-semibold tracking-wide uppercase transition-colors ${
                  location.pathname === '/'
                    ? 'text-slate-900 bg-slate-100'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
                }`}
              >
                Storefront
              </Link>
              {isAuthenticated && (
                <Link
                  to="/orders"
                  className={`px-3 py-1.5 rounded-md text-xs font-semibold tracking-wide uppercase transition-colors ${
                    location.pathname.startsWith('/orders')
                      ? 'text-slate-900 bg-slate-100'
                      : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
                  }`}
                >
                  Orders
                </Link>
              )}
            </nav>
          </div>

          {/* Right Action Controls */}
          <div className="flex items-center space-x-3 sm:space-x-4">
            {/* Cart Icon & Badge */}
            <Link
              to="/cart"
              className="relative p-2 text-slate-700 hover:text-slate-900 hover:bg-slate-100 rounded-md transition-colors"
              aria-label="Shopping Cart"
            >
              <ShoppingBag className="w-5 h-5" />
              {totalItems > 0 && (
                <span className="absolute -top-1 -right-1 bg-teal-700 text-white text-[10px] font-bold w-5 h-5 rounded-full flex items-center justify-center border-2 border-white shadow-sm">
                  {totalItems > 99 ? '99+' : totalItems}
                </span>
              )}
            </Link>

            {/* Auth State */}
            {isAuthenticated ? (
              <div className="relative" ref={dropdownRef}>
                <button
                  onClick={() => setIsUserDropdownOpen(!isUserDropdownOpen)}
                  className="flex items-center space-x-2 text-xs font-medium text-slate-700 hover:text-slate-900 bg-slate-100 hover:bg-slate-200 px-3 py-1.5 rounded-md transition-colors border border-slate-200"
                >
                  <User className="w-3.5 h-3.5 text-slate-600" />
                  <span className="max-w-[110px] truncate">{user?.username}</span>
                </button>

                {isUserDropdownOpen && (
                  <div
                    className="absolute right-0 mt-2 w-48 bg-white rounded-lg shadow-lg border border-slate-200 py-1 z-50 text-xs"
                    onClick={() => setIsUserDropdownOpen(false)}
                  >
                    <div className="px-3 py-2 border-b border-slate-100 bg-slate-50">
                      <p className="font-semibold text-slate-900 truncate">{user?.username}</p>
                      <p className="text-slate-600 truncate text-[11px]">{user?.email}</p>
                    </div>

                    <Link
                      to="/orders"
                      className="flex items-center px-3 py-2 text-slate-700 hover:bg-slate-50"
                    >
                      <Package className="w-3.5 h-3.5 mr-2 text-slate-600" />
                      Order History
                    </Link>

                    {user?.is_staff && (
                      <a
                        href={getAdminUrl()}
                        target="_blank"
                        rel="noreferrer"
                        className="flex items-center px-3 py-2 text-slate-700 hover:bg-slate-50"
                      >
                        <Shield className="w-3.5 h-3.5 mr-2 text-teal-600" />
                        Vendor Admin
                      </a>
                    )}

                    <button
                      onClick={handleLogout}
                      className="w-full flex items-center px-3 py-2 text-red-600 hover:bg-red-50 text-left border-t border-slate-100"
                    >
                      <LogOut className="w-3.5 h-3.5 mr-2" />
                      Sign Out
                    </button>
                  </div>
                )}
              </div>
            ) : (
              <div className="flex items-center space-x-2">
                <Link
                  to="/login"
                  className="text-xs font-semibold text-slate-700 hover:text-slate-900 px-3 py-1.5 rounded-md transition-colors"
                >
                  Sign In
                </Link>
                <Link
                  to="/register"
                  className="text-xs font-semibold text-white bg-slate-900 hover:bg-slate-800 px-3 py-1.5 rounded-md transition-colors shadow-sm"
                >
                  Register
                </Link>
              </div>
            )}

            {/* Mobile menu button */}
            <button
              onClick={() => setIsMenuOpen(!isMenuOpen)}
              className="md:hidden p-1.5 text-slate-700 hover:bg-slate-100 rounded-md"
              aria-label={isMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
              aria-expanded={isMenuOpen}
            >
              {isMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </div>

        {/* Mobile Navigation Dropdown */}
        {isMenuOpen && (
          <div className="md:hidden border-t border-slate-200 py-3 space-y-2">
            <Link
              to="/"
              onClick={() => setIsMenuOpen(false)}
              className="block px-3 py-2 rounded text-xs font-semibold uppercase text-slate-700 hover:bg-slate-100"
            >
              Storefront
            </Link>
            {isAuthenticated && (
              <Link
                to="/orders"
                onClick={() => setIsMenuOpen(false)}
                className="block px-3 py-2 rounded text-xs font-semibold uppercase text-slate-700 hover:bg-slate-100"
              >
                Order History
              </Link>
            )}
            {user?.is_staff && (
              <a
                href={getAdminUrl()}
                target="_blank"
                rel="noreferrer"
                className="block px-3 py-2 rounded text-xs font-semibold uppercase text-teal-700 hover:bg-teal-50"
              >
                Vendor Admin Panel
              </a>
            )}
          </div>
        )}
      </div>
    </header>
  );
};

export default Navbar;

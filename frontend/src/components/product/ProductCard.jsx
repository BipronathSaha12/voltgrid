import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ShoppingBag, ArrowRight } from 'lucide-react';
import StockBadge from './StockBadge';
import { useCart } from '../../context/CartContext';
import { useAuth } from '../../context/AuthContext';
import { getProductImageUrl, getFallbackProductImageUrl } from '../../utils/url';

const ProductCard = ({ product }) => {
  const { addToCart } = useCart();
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const [isAdding, setIsAdding] = useState(false);
  const [message, setMessage] = useState(null);

  const isOutOfStock = product.stock === 0;

  // Construct image source: use absolute image_url or derived media origin
  const imageSrc = getProductImageUrl(product);

  const handleAddToCart = async (e) => {
    e.preventDefault();
    e.stopPropagation();

    if (!isAuthenticated) {
      navigate(`/login?next=/products/${product.slug}`);
      return;
    }

    if (isOutOfStock) return;

    setIsAdding(true);
    const result = await addToCart(product.id, 1);
    setIsAdding(false);

    if (result.success) {
      setMessage('Added!');
      setTimeout(() => setMessage(null), 1800);
    } else {
      setMessage(result.message || 'Error');
      setTimeout(() => setMessage(null), 2500);
    }
  };

  return (
    <div className="group bg-white rounded-lg border border-slate-200 overflow-hidden hover:border-slate-400 hover:shadow-sm transition-all duration-200 flex flex-col">
      <Link to={`/products/${product.slug}`} className="relative block h-56 overflow-hidden bg-slate-50">
        <img
          src={imageSrc}
          alt={product.name}
          className={`w-full h-full object-cover object-center group-hover:scale-105 transition-transform duration-300 ${
            isOutOfStock ? 'grayscale opacity-75' : ''
          }`}
          onError={(e) => {
            e.target.onerror = null;
            e.target.src = getFallbackProductImageUrl(product);
          }}
        />
        {isOutOfStock && (
          <div className="absolute inset-0 bg-slate-900/10 flex items-center justify-center">
            <span className="bg-slate-900/90 text-white text-xs font-semibold px-3 py-1 rounded backdrop-blur-sm tracking-wide">
              OUT OF STOCK
            </span>
          </div>
        )}
      </Link>

      <div className="p-4 flex-grow flex flex-col justify-between">
        <div>
          <div className="flex items-center justify-between gap-2 mb-1.5">
            <span className="text-[11px] font-medium tracking-wider uppercase text-slate-600">
              {product.category?.name || 'Electronics'}
            </span>
            <StockBadge stock={product.stock} />
          </div>

          <Link to={`/products/${product.slug}`}>
            <h2 className="font-semibold text-slate-900 text-sm hover:text-slate-700 line-clamp-1">
              {product.name}
            </h2>
          </Link>
          <p className="text-xs text-slate-600 mt-1 line-clamp-2 leading-relaxed">
            {product.description}
          </p>
        </div>

        <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between">
          <div className="flex flex-col">
            <span className="text-[10px] uppercase tracking-wider text-slate-600 font-medium">Price</span>
            <span className="text-base font-bold text-slate-900">
              ${parseFloat(product.price).toFixed(2)}
            </span>
          </div>

          {isOutOfStock ? (
            <button
              disabled
              className="px-3 py-1.5 bg-slate-100 text-slate-600 rounded text-xs font-semibold cursor-not-allowed border border-slate-200"
            >
              Unavailable
            </button>
          ) : (
            <button
              onClick={handleAddToCart}
              disabled={isAdding}
              className={`inline-flex items-center space-x-1.5 px-3 py-1.5 rounded text-xs font-semibold transition-colors ${
                message === 'Added!'
                  ? 'bg-teal-700 text-white'
                  : 'bg-slate-900 text-white hover:bg-slate-800'
              }`}
            >
              <ShoppingBag className="w-3.5 h-3.5" />
              <span>{message || (isAdding ? 'Adding...' : 'Add to Cart')}</span>
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

export default ProductCard;

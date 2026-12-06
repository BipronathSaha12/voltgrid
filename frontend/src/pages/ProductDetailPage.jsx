import React, { useState, useEffect } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { ShoppingBag, ArrowLeft, ShieldCheck, Truck, RefreshCcw } from 'lucide-react';
import { catalogService } from '../services/catalog.service';
import StockBadge from '../components/product/StockBadge';
import { ProductDetailSkeleton } from '../components/common/Skeleton';
import { useCart } from '../context/CartContext';
import { useAuth } from '../context/AuthContext';
import { getProductImageUrl, getFallbackProductImageUrl } from '../utils/url';

const ProductDetailPage = () => {
  const { slug } = useParams();
  const navigate = useNavigate();
  const { addToCart } = useCart();
  const { isAuthenticated } = useAuth();

  const [product, setProduct] = useState(null);
  const [quantity, setQuantity] = useState(1);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [message, setMessage] = useState(null);

  useEffect(() => {
    const loadProduct = async () => {
      setIsLoading(true);
      try {
        const data = await catalogService.getProductBySlug(slug);
        setProduct(data);
        setQuantity(1);
      } catch (err) {
        console.error('Failed to load product details:', err);
        setProduct(null);
      } finally {
        setIsLoading(false);
      }
    };
    loadProduct();
  }, [slug]);

  if (isLoading) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
        <ProductDetailSkeleton />
      </div>
    );
  }

  if (!product) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 text-center space-y-4">
        <p className="text-slate-900 font-bold text-lg">Product Not Found</p>
        <p className="text-slate-600 text-xs">The requested hardware slug could not be located in our catalog.</p>
        <Link
          to="/"
          className="inline-flex items-center space-x-2 px-4 py-2 bg-slate-900 text-white rounded text-xs font-semibold"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>Return to Storefront</span>
        </Link>
      </div>
    );
  }

  const isOutOfStock = product.stock === 0;
  const imageSrc = getProductImageUrl(product);

  const handleAddToCart = async () => {
    if (!isAuthenticated) {
      navigate(`/login?next=/products/${product.slug}`);
      return;
    }
    if (isOutOfStock) return;

    setIsSubmitting(true);
    const result = await addToCart(product.id, quantity);
    setIsSubmitting(false);

    if (result.success) {
      setMessage({ type: 'success', text: `Added ${quantity} unit(s) to your cart.` });
      setTimeout(() => setMessage(null), 3000);
    } else {
      setMessage({ type: 'error', text: result.message || 'Could not add to cart.' });
      setTimeout(() => setMessage(null), 3500);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Breadcrumb */}
      <nav className="flex items-center space-x-2 text-xs text-slate-600">
        <Link to="/" className="hover:text-slate-900 flex items-center space-x-1">
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>Catalog</span>
        </Link>
        <span>/</span>
        <span className="text-slate-600 uppercase font-mono text-[11px]">{product.category?.name}</span>
        <span>/</span>
        <span className="text-slate-900 font-medium truncate max-w-xs">{product.name}</span>
      </nav>

      {/* Main Product Canvas */}
      <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8 lg:gap-12 p-6 md:p-10">
          {/* Left Column: Image Canvas */}
          <div className="space-y-4">
            <div className="relative rounded-lg overflow-hidden bg-slate-50 border border-slate-200 aspect-square flex items-center justify-center">
              <img
                src={imageSrc}
                alt={product.name}
                className={`w-full h-full object-cover object-center ${
                  isOutOfStock ? 'grayscale opacity-80' : ''
                }`}
                onError={(e) => {
                  e.target.onerror = null;
                  e.target.src = getFallbackProductImageUrl(product);
                }}
              />
              {isOutOfStock && (
                <div className="absolute top-4 right-4 bg-slate-900/90 text-white font-mono text-xs px-3 py-1 rounded backdrop-blur-sm tracking-wide">
                  OUT OF STOCK
                </div>
              )}
            </div>
            <div className="flex items-center justify-between text-[11px] text-slate-600 font-mono">
              <span>SKU: VG-{product.id.toString().padStart(5, '0')}</span>
              <span>VERIFIED HARDWARE ASSET</span>
            </div>
          </div>

          {/* Right Column: Metadata, Specifications & Order Actions */}
          <div className="flex flex-col justify-between space-y-6">
            <div className="space-y-4">
              <div className="flex items-center justify-between gap-2">
                <span className="inline-block bg-slate-100 text-slate-700 px-2.5 py-0.5 rounded text-[11px] font-semibold tracking-wider uppercase">
                  {product.category?.name}
                </span>
                <StockBadge stock={product.stock} size="lg" />
              </div>

              <h1 className="text-2xl lg:text-3xl font-bold tracking-tight text-slate-900">
                {product.name}
              </h1>

              <div className="flex items-baseline space-x-2">
                <span className="text-3xl font-extrabold text-slate-900 font-mono">
                  ${parseFloat(product.price).toFixed(2)}
                </span>
                <span className="text-xs text-slate-600 uppercase tracking-wider font-semibold">USD</span>
              </div>

              <div className="border-t border-b border-slate-100 py-4">
                <h2 className="text-xs font-semibold text-slate-900 uppercase tracking-wider mb-2">
                  Technical Specifications & Overview
                </h2>
                <p className="text-sm text-slate-600 leading-relaxed whitespace-pre-line">
                  {product.description}
                </p>
              </div>

              {/* Inventory details */}
              <div className="text-xs text-slate-600 space-y-1">
                <div className="flex items-center justify-between py-1 border-b border-slate-50">
                  <span className="text-slate-600">Inventory Status</span>
                  <span className="font-semibold text-slate-900 font-mono">
                    {product.stock > 0 ? `${product.stock} units available` : 'Zero stock (Restocking)'}
                  </span>
                </div>
                <div className="flex items-center justify-between py-1 border-b border-slate-50">
                  <span className="text-slate-600">Order Routing</span>
                  <span className="font-semibold text-slate-900">Direct Vendor Dispatch</span>
                </div>
              </div>
            </div>

            {/* Quantity Picker & Add to Cart */}
            <div className="space-y-4 pt-4 border-t border-slate-100">
              {message && (
                <div
                  className={`p-3 rounded text-xs font-semibold ${
                    message.type === 'success'
                      ? 'bg-teal-50 text-teal-800 border border-teal-200'
                      : 'bg-red-50 text-red-800 border border-red-200'
                  }`}
                >
                  {message.text}
                </div>
              )}

              <div className="flex items-center space-x-4">
                {/* Quantity Controls bounded by stock */}
                {!isOutOfStock && (
                  <div className="flex items-center border border-slate-200 rounded-lg overflow-hidden bg-slate-50">
                    <button
                      onClick={() => setQuantity((q) => Math.max(1, q - 1))}
                      disabled={quantity <= 1}
                      aria-label="Decrease quantity"
                      className="px-3.5 py-2 text-slate-700 hover:bg-slate-200 disabled:opacity-40 text-sm font-semibold"
                    >
                      -
                    </button>
                    <span className="px-4 py-2 text-xs font-mono font-bold text-slate-900 bg-white">
                      {quantity}
                    </span>
                    <button
                      onClick={() => setQuantity((q) => Math.min(product.stock, q + 1))}
                      disabled={quantity >= product.stock}
                      aria-label="Increase quantity"
                      className="px-3.5 py-2 text-slate-700 hover:bg-slate-200 disabled:opacity-40 text-sm font-semibold"
                    >
                      +
                    </button>
                  </div>
                )}

                <button
                  onClick={handleAddToCart}
                  disabled={isOutOfStock || isSubmitting}
                  className={`flex-grow inline-flex items-center justify-center space-x-2 py-3 px-6 rounded-lg text-sm font-bold tracking-wide transition-colors ${
                    isOutOfStock
                      ? 'bg-slate-100 text-slate-600 border border-slate-200 cursor-not-allowed'
                      : 'bg-slate-900 text-white hover:bg-slate-800 shadow-sm'
                  }`}
                >
                  <ShoppingBag className="w-4 h-4" />
                  <span>
                    {isOutOfStock
                      ? 'Currently Out of Stock'
                      : isSubmitting
                      ? 'Adding...'
                      : `Add ${quantity > 1 ? `${quantity} Units` : ''} to Cart`}
                  </span>
                </button>
              </div>

              {/* Value Propositions */}
              <div className="grid grid-cols-2 gap-3 pt-2 text-[11px] text-slate-600">
                <div className="flex items-center space-x-2">
                  <ShieldCheck className="w-3.5 h-3.5 text-teal-600 flex-shrink-0" />
                  <span>2-Year Manufacturer Warranty</span>
                </div>
                <div className="flex items-center space-x-2">
                  <Truck className="w-3.5 h-3.5 text-teal-600 flex-shrink-0" />
                  <span>Insured Express Delivery</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ProductDetailPage;

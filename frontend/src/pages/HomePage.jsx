import React, { useState, useEffect, useCallback } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Search, SlidersHorizontal, X } from 'lucide-react';
import { catalogService } from '../services/catalog.service';
import ProductCard from '../components/product/ProductCard';
import { ProductCardSkeleton } from '../components/common/Skeleton';

const PAGE_SIZE = 12;

function getPaginationRange(currentPage, totalPages) {
  if (totalPages <= 7) {
    return Array.from({ length: totalPages }, (_, idx) => idx + 1);
  }
  const pages = [1];
  let start = Math.max(2, currentPage - 1);
  let end = Math.min(totalPages - 1, currentPage + 1);

  if (currentPage <= 3) {
    end = Math.min(totalPages - 1, 4);
  } else if (currentPage >= totalPages - 2) {
    start = Math.max(2, totalPages - 3);
  }

  if (start > 2) pages.push('ellipsis-left');
  for (let p = start; p <= end; p += 1) {
    pages.push(p);
  }
  if (end < totalPages - 1) pages.push('ellipsis-right');
  pages.push(totalPages);
  return pages;
}

const HomePage = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const selectedCategory = searchParams.get('category') || '';

  const [categories, setCategories] = useState([]);
  const [products, setProducts] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [currentPage, setCurrentPage] = useState(1);
  const [pageInput, setPageInput] = useState('1');
  const [isLoading, setIsLoading] = useState(true);
  const [fetchError, setFetchError] = useState(null);

  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [sortBy, setSortBy] = useState('-created_at');
  const [inStockOnly, setInStockOnly] = useState(false);

  // Reset to page 1 when URL category changes
  useEffect(() => {
    setCurrentPage(1);
  }, [selectedCategory]);

  // Debounce search input
  useEffect(() => {
    if (searchTerm === debouncedSearch) return;
    const handler = setTimeout(() => {
      setDebouncedSearch(searchTerm);
      setCurrentPage(1);
    }, 300);
    return () => clearTimeout(handler);
  }, [searchTerm, debouncedSearch]);

  // Load categories once
  useEffect(() => {
    const loadCategories = async () => {
      try {
        const data = await catalogService.getCategories();
        setCategories(data);
      } catch (err) {
        console.error('Failed to load categories:', err);
      }
    };
    loadCategories();
  }, []);

  // Fetch products
  const fetchProducts = useCallback(async () => {
    setIsLoading(true);
    setFetchError(null);
    try {
      const params = {
        page: currentPage,
      };
      if (sortBy && sortBy !== '-created_at') {
        params.ordering = sortBy;
      }
      if (selectedCategory) {
        params.category = selectedCategory;
      }
      if (debouncedSearch) {
        params.search = debouncedSearch;
      }
      if (inStockOnly) {
        params.in_stock = true;
      }

      const data = await catalogService.getProducts(params);
      setProducts(data.results || data);
      setTotalCount(data.count ?? (data.results ? data.results.length : data.length));
      setTotalPages(data.count ? Math.ceil(data.count / PAGE_SIZE) : 1);
    } catch (err) {
      console.error('Failed to fetch products:', err);
      setProducts([]);
      setTotalCount(0);
      setTotalPages(1);
      setFetchError(
        !err.response
          ? 'Unable to reach the VoltGrid catalog API. If the backend is waking up on a free tier, wait a moment and retry.'
          : err.response?.data?.detail || 'Failed to load hardware catalog from the server.'
      );
    } finally {
      setIsLoading(false);
    }
  }, [currentPage, selectedCategory, debouncedSearch, sortBy, inStockOnly]);

  useEffect(() => {
    setPageInput(String(currentPage));
  }, [currentPage]);

  const goToPage = (page) => {
    const clamped = Math.max(1, Math.min(totalPages, page));
    setCurrentPage(clamped);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handlePageJump = (e) => {
    e.preventDefault();
    const parsed = Number.parseInt(pageInput, 10);
    if (!Number.isNaN(parsed)) {
      goToPage(parsed);
    }
  };

  useEffect(() => {
    fetchProducts();
  }, [fetchProducts]);

  const handleCategorySelect = (slug) => {
    setCurrentPage(1);
    if (slug) {
      setSearchParams({ category: slug });
    } else {
      setSearchParams({});
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Editorial Header / Hero */}
      <section className="bg-white border border-slate-200 rounded-xl p-6 md:p-8">
        <div className="max-w-3xl">
          <div className="inline-flex items-center space-x-2 bg-slate-100 text-slate-700 px-2.5 py-1 rounded text-[11px] font-mono uppercase tracking-wider mb-3">
            <span>Hardware Catalog // 2026 Release</span>
          </div>
          <h1 className="text-2xl md:text-3xl font-bold tracking-tight text-slate-900">
            Precision Electronics & Daily Carry Gear
          </h1>
          <p className="mt-2 text-sm text-slate-600 leading-relaxed">
            Explore wearables, ANC audio, mechanical keyboards, GaN fast chargers, and desk accessories built for everyday work and travel.
          </p>
        </div>
      </section>

      {/* Filter and Discovery Toolbar */}
      <section className="space-y-4">
        {/* Category Pills */}
        <div className="flex items-center space-x-2 overflow-x-auto pb-2 scrollbar-none">
          <button
            onClick={() => handleCategorySelect('')}
            className={`px-3.5 py-1.5 rounded-full text-xs font-semibold tracking-wide transition-colors whitespace-nowrap ${
              selectedCategory === ''
                ? 'bg-slate-900 text-white'
                : 'bg-white text-slate-600 border border-slate-200 hover:border-slate-400'
            }`}
          >
            All Products
          </button>
          {categories.map((cat) => (
            <button
              key={cat.id}
              onClick={() => handleCategorySelect(cat.slug)}
              className={`px-3.5 py-1.5 rounded-full text-xs font-semibold tracking-wide transition-colors whitespace-nowrap ${
                selectedCategory === cat.slug
                  ? 'bg-slate-900 text-white'
                  : 'bg-white text-slate-600 border border-slate-200 hover:border-slate-400'
              }`}
            >
              {cat.name}
            </button>
          ))}
        </div>

        {/* Search, Sort & Options Bar */}
        <div className="bg-white border border-slate-200 rounded-lg p-3 flex flex-col md:flex-row items-stretch md:items-center justify-between gap-3">
          {/* Search Input */}
          <div className="relative flex-grow max-w-md">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-600" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search gadgets, specs, keyboards..."
              aria-label="Search gadgets"
              className="w-full pl-9 pr-8 py-1.5 bg-slate-50 border border-slate-200 rounded text-xs text-slate-900 focus:bg-white focus:border-slate-900 transition-colors"
            />
            {searchTerm && (
              <button
                onClick={() => setSearchTerm('')}
                aria-label="Clear search"
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-600 hover:text-slate-900"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>

          <div className="flex items-center space-x-3 text-xs">
            {/* In-Stock Toggle */}
            <label className="inline-flex items-center space-x-1.5 cursor-pointer text-slate-700 select-none">
              <input
                type="checkbox"
                checked={inStockOnly}
                onChange={(e) => {
                  setInStockOnly(e.target.checked);
                  setCurrentPage(1);
                }}
                className="rounded border-slate-300 text-slate-900 focus:ring-0"
              />
              <span>In Stock Only</span>
            </label>

            <span className="text-slate-400" aria-hidden="true">|</span>

            {/* Sort Selector */}
            <div className="flex items-center space-x-1.5">
              <SlidersHorizontal className="w-3.5 h-3.5 text-slate-600" />
              <select
                value={sortBy}
                aria-label="Sort products"
                onChange={(e) => {
                  setSortBy(e.target.value);
                  setCurrentPage(1);
                }}
                className="bg-slate-50 border border-slate-200 rounded py-1 px-2 text-xs text-slate-700 focus:bg-white focus:border-slate-900"
              >
                <option value="-created_at">Newest Arrivals</option>
                <option value="price">Price: Low to High</option>
                <option value="-price">Price: High to Low</option>
                <option value="name">Alphabetical</option>
              </select>
            </div>
          </div>
        </div>
      </section>

      {/* Product Grid */}
      <section>
        {isLoading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
            {[...Array(8)].map((_, i) => (
              <ProductCardSkeleton key={i} />
            ))}
          </div>
        ) : fetchError ? (
          <div className="bg-white border border-red-200 rounded-xl p-10 text-center space-y-3">
            <p className="text-red-800 font-semibold text-sm">Catalog Service Unavailable</p>
            <p className="text-slate-600 text-xs max-w-md mx-auto leading-relaxed">
              {fetchError}
            </p>
            <button
              type="button"
              onClick={fetchProducts}
              className="mt-2 inline-flex items-center px-4 py-2 bg-slate-900 text-white rounded text-xs font-semibold hover:bg-slate-800"
            >
              Retry Connection
            </button>
          </div>
        ) : products.length > 0 ? (
          <div>
            <div className="text-xs text-slate-600 mb-4 font-mono">
              Showing {((currentPage - 1) * PAGE_SIZE + 1).toLocaleString()}&ndash;
              {((currentPage - 1) * PAGE_SIZE + products.length).toLocaleString()} of{' '}
              {totalCount.toLocaleString()} items
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
              {products.map((product) => (
                <ProductCard key={product.id} product={product} />
              ))}
            </div>
          </div>
        ) : (
          <div className="bg-white border border-slate-200 rounded-xl p-12 text-center space-y-3">
            <p className="text-slate-900 font-semibold text-sm">No hardware matching your criteria</p>
            <p className="text-slate-600 text-xs">
              Try adjusting your category filter, clearing your search query, or unchecking "In Stock Only".
            </p>
            <button
              onClick={() => {
                setSearchTerm('');
                setInStockOnly(false);
                setSearchParams({});
              }}
              className="mt-2 inline-flex items-center px-3 py-1.5 bg-slate-900 text-white rounded text-xs font-semibold"
            >
              Reset Filters
            </button>
          </div>
        )}

        {/* Pagination Controls */}
        {!isLoading && totalPages > 1 && (
          <div className="mt-8 flex flex-col sm:flex-row items-center justify-between gap-4 border-t border-slate-200 pt-6">
            <div className="text-xs font-mono text-slate-600">
              Page {currentPage.toLocaleString()} of {totalPages.toLocaleString()} ({totalCount.toLocaleString()} total products)
            </div>

            <nav aria-label="Catalog pagination" className="flex flex-wrap items-center justify-center gap-1.5">
              <button
                type="button"
                onClick={() => goToPage(currentPage - 1)}
                disabled={currentPage === 1}
                className="px-3 py-1.5 rounded border border-slate-200 text-xs font-semibold text-slate-700 bg-white disabled:opacity-40 disabled:cursor-not-allowed hover:bg-slate-50"
              >
                Previous
              </button>

              {getPaginationRange(currentPage, totalPages).map((token) =>
                typeof token === 'string' ? (
                  <span key={token} className="px-2 py-1 text-xs font-mono text-slate-600" aria-hidden="true">
                    &hellip;
                  </span>
                ) : (
                  <button
                    key={token}
                    type="button"
                    onClick={() => goToPage(token)}
                    aria-current={token === currentPage ? 'page' : undefined}
                    className={`min-w-[34px] px-2.5 py-1.5 rounded text-xs font-mono font-semibold border transition-colors ${
                      token === currentPage
                        ? 'bg-slate-900 text-white border-slate-900'
                        : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
                    }`}
                  >
                    {token}
                  </button>
                )
              )}

              <button
                type="button"
                onClick={() => goToPage(currentPage + 1)}
                disabled={currentPage === totalPages}
                className="px-3 py-1.5 rounded border border-slate-200 text-xs font-semibold text-slate-700 bg-white disabled:opacity-40 disabled:cursor-not-allowed hover:bg-slate-50"
              >
                Next
              </button>
            </nav>

            {totalPages > 7 && (
              <form onSubmit={handlePageJump} className="flex items-center space-x-1.5 text-xs">
                <label htmlFor="catalog-page-jump" className="text-slate-600 font-mono">
                  Go to:
                </label>
                <input
                  id="catalog-page-jump"
                  type="number"
                  min={1}
                  max={totalPages}
                  value={pageInput}
                  onChange={(e) => setPageInput(e.target.value)}
                  className="w-16 px-2 py-1 border border-slate-300 rounded text-xs font-mono text-slate-900 bg-white"
                />
                <button
                  type="submit"
                  className="px-2.5 py-1 bg-slate-900 text-white rounded text-xs font-semibold hover:bg-slate-800"
                >
                  Go
                </button>
              </form>
            )}
          </div>
        )}
      </section>
    </div>
  );
};

export default HomePage;

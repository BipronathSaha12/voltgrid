import React from 'react';

const StockBadge = ({ stock, size = 'sm' }) => {
  const isOutOfStock = stock === 0;
  const isLowStock = stock > 0 && stock <= 5;

  const sizeClasses = size === 'lg' ? 'px-3 py-1 text-xs' : 'px-2 py-0.5 text-[11px]';

  if (isOutOfStock) {
    return (
      <span
        className={`inline-flex items-center font-semibold rounded-full bg-red-50 text-red-700 border border-red-200 tracking-wide uppercase ${sizeClasses}`}
      >
        <span className="w-1.5 h-1.5 mr-1.5 rounded-full bg-red-600"></span>
        Out of Stock
      </span>
    );
  }

  if (isLowStock) {
    return (
      <span
        className={`inline-flex items-center font-semibold rounded-full bg-amber-50 text-amber-700 border border-amber-200 tracking-wide ${sizeClasses}`}
      >
        <span className="w-1.5 h-1.5 mr-1.5 rounded-full bg-amber-500 animate-pulse"></span>
        Only {stock} left
      </span>
    );
  }

  return (
    <span
      className={`inline-flex items-center font-medium rounded-full bg-teal-50 text-teal-800 border border-teal-200 tracking-wide ${sizeClasses}`}
    >
      <span className="w-1.5 h-1.5 mr-1.5 rounded-full bg-teal-600"></span>
      In Stock ({stock})
    </span>
  );
};

export default StockBadge;

import React from 'react';

export const ProductCardSkeleton = () => (
  <div className="bg-white rounded-lg border border-slate-200 overflow-hidden flex flex-col animate-pulse">
    <div className="h-56 bg-slate-100 w-full"></div>
    <div className="p-4 space-y-3 flex-grow flex flex-col">
      <div className="flex justify-between items-center">
        <div className="h-3 bg-slate-200 rounded w-20"></div>
        <div className="h-4 bg-slate-200 rounded-full w-16"></div>
      </div>
      <div className="h-4 bg-slate-200 rounded w-3/4"></div>
      <div className="h-3 bg-slate-200 rounded w-full"></div>
      <div className="mt-auto pt-3 border-t border-slate-100 flex items-center justify-between">
        <div className="h-5 bg-slate-200 rounded w-16"></div>
        <div className="h-8 bg-slate-200 rounded w-24"></div>
      </div>
    </div>
  </div>
);

export const ProductDetailSkeleton = () => (
  <div className="grid grid-cols-1 md:grid-cols-2 gap-10 animate-pulse">
    <div className="h-96 md:h-[480px] bg-slate-100 rounded-xl border border-slate-200"></div>
    <div className="space-y-4 flex flex-col justify-center">
      <div className="h-4 bg-slate-200 rounded w-24"></div>
      <div className="h-8 bg-slate-200 rounded w-3/4"></div>
      <div className="h-6 bg-slate-200 rounded w-32"></div>
      <div className="h-20 bg-slate-200 rounded w-full"></div>
      <div className="h-12 bg-slate-200 rounded w-full"></div>
    </div>
  </div>
);

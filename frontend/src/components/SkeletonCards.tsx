import React from "react";

export function SkeletonCards({ count = 6, columns = "grid-cols-1 md:grid-cols-2 lg:grid-cols-3" }: { count?: number; columns?: string }) {
  return (
    <div className={`grid ${columns} gap-5`} aria-busy="true" aria-label="Loading content">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-3 animate-pulse">
          <div className="flex items-center justify-between gap-2">
            <div className="h-5 w-24 bg-slate-200 rounded-full" />
            <div className="h-4 w-16 bg-slate-100 rounded" />
          </div>
          <div className="h-5 w-3/4 bg-slate-200 rounded" />
          <div className="space-y-1.5">
            <div className="h-3.5 w-full bg-slate-100 rounded" />
            <div className="h-3.5 w-5/6 bg-slate-100 rounded" />
          </div>
          <div className="pt-2 flex justify-between items-center">
            <div className="h-4 w-24 bg-emerald-100 rounded" />
            <div className="h-4 w-20 bg-slate-100 rounded" />
          </div>
        </div>
      ))}
    </div>
  );
}

export function DetailPageSkeleton() {
  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-6 animate-pulse" aria-busy="true" aria-label="Loading page">
      <div className="h-4 w-40 bg-slate-200 rounded" />
      <div className="bg-white border border-slate-200 rounded-2xl p-6 sm:p-8 shadow-sm space-y-4">
        <div className="flex gap-2">
          <div className="h-6 w-32 bg-emerald-100 rounded-full" />
          <div className="h-6 w-24 bg-slate-100 rounded-full" />
        </div>
        <div className="h-8 w-2/3 bg-slate-200 rounded" />
        <div className="h-4 w-1/2 bg-slate-100 rounded" />
        <div className="space-y-2 pt-2">
          <div className="h-4 w-full bg-slate-100 rounded" />
          <div className="h-4 w-5/6 bg-slate-100 rounded" />
        </div>
        <div className="flex gap-3 pt-3">
          <div className="h-11 w-48 bg-emerald-100 rounded-xl" />
          <div className="h-11 w-40 bg-slate-100 rounded-xl" />
        </div>
      </div>
      <SkeletonCards count={3} columns="grid-cols-1 md:grid-cols-3" />
    </div>
  );
}

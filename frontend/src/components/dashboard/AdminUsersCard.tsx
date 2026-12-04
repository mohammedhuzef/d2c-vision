import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { api, type AdminUserStats } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { Users, UserPlus, Calendar, ShieldCheck, RefreshCw, Activity } from 'lucide-react';

export const AdminUsersCard: React.FC = () => {
  const { profile, isAdmin } = useAuth();

  const {
    data: stats,
    isLoading,
    isError,
    error,
    refetch,
    isFetching,
  } = useQuery<AdminUserStats>({
    queryKey: ['adminUserStats'],
    queryFn: () => api.auth.getAdminStats(),
    enabled: isAdmin,
    staleTime: 1000 * 30, // 30 seconds
  });

  // Only render if the current user has the admin role
  if (!isAdmin) {
    return null;
  }

  return (
    <div className="bg-white rounded-2xl border border-indigo-200/80 shadow-xs p-5 space-y-4 relative overflow-hidden animate-in fade-in duration-200">
      {/* Decorative subtle background gradient for admin badge */}
      <div className="absolute top-0 right-0 w-64 h-64 bg-gradient-to-bl from-indigo-500/5 via-emerald-500/5 to-transparent rounded-full pointer-events-none -mr-16 -mt-16" />

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 pb-3 border-b border-slate-100">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-xl bg-indigo-50 border border-indigo-200/60 flex items-center justify-center text-indigo-600">
            <Users className="w-4 h-4" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-xs sm:text-sm font-bold text-slate-900 tracking-tight">
                User Registration & Activity Statistics
              </h3>
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-indigo-50 text-indigo-700 border border-indigo-200/60">
                <ShieldCheck className="w-3 h-3 text-indigo-600" />
                Admin Only
              </span>
            </div>
            <p className="text-[11px] text-slate-500">
              Live account counts aggregated directly from Supabase <code className="font-mono text-[10.5px] bg-slate-100 px-1 py-0.5 rounded text-slate-700">auth.users</code>
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={() => refetch()}
          disabled={isFetching}
          className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl border border-slate-200 bg-slate-50 hover:bg-slate-100 text-slate-600 text-[11px] font-semibold transition-all cursor-pointer disabled:opacity-50 self-start sm:self-auto"
        >
          <RefreshCw className={`w-3 h-3 ${isFetching ? 'animate-spin text-indigo-600' : 'text-slate-400'}`} />
          <span>{isFetching ? 'Refreshing...' : 'Refresh'}</span>
        </button>
      </div>

      {/* Content */}
      {isLoading ? (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 py-2">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="p-4 rounded-xl bg-slate-50 border border-slate-100 animate-pulse space-y-2">
              <div className="w-16 h-3 bg-slate-200 rounded" />
              <div className="w-12 h-6 bg-slate-200 rounded" />
            </div>
          ))}
        </div>
      ) : isError ? (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs">
          Failed to load user statistics: {error instanceof Error ? error.message : 'Unknown error'}
        </div>
      ) : (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
          {/* Card 1: Total Users */}
          <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200/80 flex items-center justify-between">
            <div>
              <span className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider block">
                Total Users
              </span>
              <span className="text-xl sm:text-2xl font-extrabold text-slate-900 font-mono-nums">
                {stats?.total_users ?? 0}
              </span>
            </div>
            <div className="w-8 h-8 rounded-lg bg-white border border-slate-200 flex items-center justify-center text-slate-600 shadow-2xs">
              <Users className="w-4 h-4" />
            </div>
          </div>

          {/* Card 2: New Today */}
          <div className="p-3.5 rounded-xl bg-emerald-50/60 border border-emerald-200/80 flex items-center justify-between">
            <div>
              <span className="text-[11px] font-semibold text-emerald-700 uppercase tracking-wider block">
                New Today
              </span>
              <span className="text-xl sm:text-2xl font-extrabold text-emerald-950 font-mono-nums">
                +{stats?.new_today ?? 0}
              </span>
            </div>
            <div className="w-8 h-8 rounded-lg bg-white border border-emerald-200 flex items-center justify-center text-emerald-600 shadow-2xs">
              <UserPlus className="w-4 h-4" />
            </div>
          </div>

          {/* Card 3: New in Last 7 Days */}
          <div className="p-3.5 rounded-xl bg-indigo-50/60 border border-indigo-200/80 flex items-center justify-between">
            <div>
              <span className="text-[11px] font-semibold text-indigo-700 uppercase tracking-wider block">
                New Last 7 Days
              </span>
              <span className="text-xl sm:text-2xl font-extrabold text-indigo-950 font-mono-nums">
                +{stats?.new_last_7_days ?? 0}
              </span>
            </div>
            <div className="w-8 h-8 rounded-lg bg-white border border-indigo-200 flex items-center justify-center text-indigo-600 shadow-2xs">
              <Calendar className="w-4 h-4" />
            </div>
          </div>

          {/* Card 4: Signed In Today */}
          <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200/80 flex items-center justify-between">
            <div>
              <span className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider block">
                Active Today
              </span>
              <span className="text-xl sm:text-2xl font-extrabold text-slate-900 font-mono-nums">
                {stats?.signed_in_today ?? 0}
              </span>
            </div>
            <div className="w-8 h-8 rounded-lg bg-white border border-slate-200 flex items-center justify-center text-slate-600 shadow-2xs">
              <Activity className="w-4 h-4" />
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

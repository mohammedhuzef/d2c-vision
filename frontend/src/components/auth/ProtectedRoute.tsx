import React from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { Sparkles } from 'lucide-react';

export const ProtectedRoute: React.FC = () => {
  const { session, user, isEmailVerified, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="min-h-screen bg-[#F8FAFC] flex flex-col items-center justify-center p-4">
        <div className="flex flex-col items-center gap-3 text-center">
          <div className="w-10 h-10 rounded-2xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center animate-pulse">
            <Sparkles className="w-5 h-5 text-emerald-600" />
          </div>
          <span className="text-xs font-semibold text-slate-700 tracking-wide">
            Verifying Workspace Credentials...
          </span>
          <span className="text-[11px] text-slate-400 font-mono-nums">
            Secure Session Handshake
          </span>
        </div>
      </div>
    );
  }

  if (!session) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  // A user must not reach the dashboard or call backend until email is verified
  if (!isEmailVerified) {
    return <Navigate to="/verify" state={{ email: user?.email, from: location }} replace />;
  }

  return <Outlet />;
};

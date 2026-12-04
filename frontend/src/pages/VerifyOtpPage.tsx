import React, { useState, useEffect, useRef } from 'react';
import { Link, useNavigate, useLocation, useSearchParams } from 'react-router-dom';
import { supabase } from '../lib/supabaseClient';
import { useAuth } from '../context/AuthContext';
import { Sparkles, ArrowRight, Mail, KeyRound, AlertCircle, CheckCircle2, RefreshCw } from 'lucide-react';

export const VerifyOtpPage: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams] = useSearchParams();
  const { isEmailVerified } = useAuth();

  // Retrieve email passed via navigation state or query parameter
  const initialEmail =
    (location.state as { email?: string; autoResend?: boolean })?.email ||
    searchParams.get('email') ||
    '';
  const autoResendTriggered = (location.state as { email?: string; autoResend?: boolean })?.autoResend;

  const [email, setEmail] = useState<string>(initialEmail);
  const [otp, setOtp] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);
  const [resending, setResending] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [cooldown, setCooldown] = useState<number>(autoResendTriggered ? 60 : 0);

  const inputRef = useRef<HTMLInputElement>(null);
  const autoResentRef = useRef<boolean>(false);

  // If already verified, go to dashboard
  useEffect(() => {
    if (isEmailVerified) {
      navigate('/dashboard', { replace: true });
    }
  }, [isEmailVerified, navigate]);

  // Handle 60s countdown timer for Resend button
  useEffect(() => {
    if (cooldown <= 0) return;
    const timer = setInterval(() => {
      setCooldown((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, [cooldown]);

  // Handle automatic resend if redirected from Login (email not confirmed)
  useEffect(() => {
    if (autoResendTriggered && initialEmail && !autoResentRef.current) {
      autoResentRef.current = true;
      setSuccessMessage('Your email is unconfirmed. A new 6-digit code has been sent to your inbox.');
      supabase.auth.resend({
        type: 'signup',
        email: initialEmail.trim(),
      }).catch((err) => {
        console.warn('[VerifyOtp] Auto-resend notice:', err);
      });
    }
  }, [autoResendTriggered, initialEmail]);

  // Auto-focus OTP input on mount
  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  const handleVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    setSuccessMessage(null);

    const cleanEmail = email.trim();
    const cleanOtp = otp.trim().replace(/\s+/g, '');

    if (!cleanEmail) {
      setErrorMessage('Please provide the email address used during signup.');
      return;
    }

    if (!cleanOtp || cleanOtp.length < 6) {
      setErrorMessage('Please enter the full 6-digit verification code.');
      return;
    }

    setLoading(true);
    try {
      const { data, error } = await supabase.auth.verifyOtp({
        email: cleanEmail,
        token: cleanOtp,
        type: 'signup',
      });

      if (error) {
        setErrorMessage(
          error.message || 'The verification code is incorrect or has expired. Please try again or request a new code.'
        );
        return;
      }

      if (data.session) {
        // Verification successful, session established
        navigate('/dashboard', { replace: true });
      } else {
        // Fallback: verification succeeded, navigate to login
        navigate('/login', {
          state: { message: 'Email verified successfully! You can now sign in.' },
          replace: true,
        });
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'An unexpected error occurred during OTP verification.';
      setErrorMessage(msg);
    } finally {
      setLoading(false);
    }
  };

  const handleResendCode = async () => {
    const cleanEmail = email.trim();
    if (!cleanEmail) {
      setErrorMessage('Please enter your email to resend the verification code.');
      return;
    }

    if (cooldown > 0 || resending) return;

    setResending(true);
    setErrorMessage(null);
    setSuccessMessage(null);

    try {
      const { error } = await supabase.auth.resend({
        type: 'signup',
        email: cleanEmail,
      });

      if (error) {
        setErrorMessage(error.message || 'Unable to resend verification code. Please wait a moment and try again.');
      } else {
        setSuccessMessage('A fresh 6-digit code has been sent to your email.');
        setCooldown(60);
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to resend code.';
      setErrorMessage(msg);
    } finally {
      setResending(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F8FAFC] flex flex-col justify-center py-12 sm:px-6 lg:px-8 font-sans selection:bg-emerald-500/20">
      <div className="sm:mx-auto sm:w-full sm:max-w-md text-center">
        {/* Monogram Brand Header */}
        <div className="inline-flex items-center justify-center w-12 h-12 rounded-2xl bg-slate-900 shadow-md mb-4 border border-slate-800">
          <KeyRound className="w-6 h-6 text-emerald-400" />
        </div>
        <h2 className="text-2xl font-extrabold text-slate-900 tracking-tight">
          Verify your email
        </h2>
        <p className="mt-1.5 text-xs text-slate-500 max-w-sm mx-auto">
          We sent a 6-digit verification code to{' '}
          <span className="font-semibold text-slate-800 break-all">
            {email || 'your email address'}
          </span>
          . Enter the code below to activate your account.
        </p>
      </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md px-4 sm:px-0">
        <div className="bg-white py-8 px-6 sm:px-10 shadow-xs border border-slate-200/80 rounded-2xl">
          {/* Error Alert */}
          {errorMessage && (
            <div className="mb-6 p-4 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700 flex items-start gap-2.5">
              <AlertCircle className="w-4 h-4 text-rose-500 shrink-0 mt-0.5" />
              <div className="leading-relaxed font-medium">{errorMessage}</div>
            </div>
          )}

          {/* Success Alert */}
          {successMessage && (
            <div className="mb-6 p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 flex items-start gap-2.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
              <div className="leading-relaxed font-medium">{successMessage}</div>
            </div>
          )}

          <form onSubmit={handleVerify} className="space-y-5">
            {/* If email wasn't passed via navigation, allow user to input it */}
            {!initialEmail && (
              <div>
                <label
                  htmlFor="email"
                  className="block text-xs font-semibold text-slate-700 mb-1.5"
                >
                  Email Address
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none">
                    <Mail className="h-4 w-4 text-slate-400" />
                  </div>
                  <input
                    id="email"
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@company.com"
                    className="block w-full pl-10 pr-3 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 placeholder:text-slate-400 focus:outline-none focus:border-emerald-500 focus:bg-white focus:ring-1 focus:ring-emerald-500 transition-all"
                  />
                </div>
              </div>
            )}

            {/* 6-Digit OTP Code Input */}
            <div>
              <label
                htmlFor="otp"
                className="block text-xs font-semibold text-slate-700 mb-1.5"
              >
                6-Digit Verification Code
              </label>
              <div className="relative">
                <input
                  ref={inputRef}
                  id="otp"
                  type="text"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  maxLength={6}
                  required
                  value={otp}
                  onChange={(e) => {
                    const val = e.target.value.replace(/[^0-9]/g, '').slice(0, 6);
                    setOtp(val);
                  }}
                  placeholder="123456"
                  className="block w-full text-center tracking-[0.5em] font-mono text-xl font-bold py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-900 placeholder:text-slate-300 placeholder:font-normal focus:outline-none focus:border-emerald-500 focus:bg-white focus:ring-2 focus:ring-emerald-500/20 transition-all"
                />
              </div>
              <p className="mt-1.5 text-[11px] text-slate-400 text-center">
                Check your Gmail inbox and Spam/Promotions folder
              </p>
            </div>

            {/* Verify Button */}
            <button
              type="submit"
              disabled={loading || otp.length < 6}
              className="w-full btn-primary-gradient py-2.5 px-4 rounded-xl text-xs font-semibold text-white shadow-xs hover:bg-emerald-700 active:scale-[0.98] transition-all flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? (
                <>
                  <RefreshCw className="w-4 h-4 animate-spin" />
                  <span>Verifying Code...</span>
                </>
              ) : (
                <>
                  <span>Verify Email & Continue</span>
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </button>
          </form>

          {/* Resend Code Section with 60s Cooldown */}
          <div className="mt-6 pt-5 border-t border-slate-100 flex flex-col items-center gap-2 text-center">
            <span className="text-xs text-slate-500">
              Didn&apos;t receive the code?
            </span>
            <button
              type="button"
              disabled={cooldown > 0 || resending}
              onClick={handleResendCode}
              className="text-xs font-semibold text-emerald-600 hover:text-emerald-700 disabled:text-slate-400 disabled:cursor-not-allowed flex items-center gap-1.5 cursor-pointer transition-colors"
            >
              {resending ? (
                <>
                  <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                  <span>Sending code...</span>
                </>
              ) : cooldown > 0 ? (
                <span>Resend code in {cooldown}s</span>
              ) : (
                <>
                  <RefreshCw className="w-3.5 h-3.5" />
                  <span>Resend code</span>
                </>
              )}
            </button>
          </div>

          {/* Back to Login link */}
          <div className="mt-4 text-center">
            <Link
              to="/login"
              className="text-[11px] font-medium text-slate-500 hover:text-slate-800 transition-colors"
            >
              Already verified or wrong email? Return to Sign in
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};

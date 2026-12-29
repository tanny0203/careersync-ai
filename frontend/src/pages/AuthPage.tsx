import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ShieldCheck, CheckCircle2, FileSearch, Target, Lock } from 'lucide-react';
import { apiRequest } from '../api';
import { useAuth } from '../context/AuthContext';
import { Button, NoticeBanner } from '../components/ui';

type Mode = 'login' | 'register' | 'forgot' | 'reset';

export function AuthPage() {
  const { login, register, toast } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState<Mode>('login');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [resetToken, setResetToken] = useState('');
  const [devTokenNotice, setDevTokenNotice] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      if (mode === 'login') {
        await login(email, password);
        navigate('/');
      } else if (mode === 'register') {
        await register(fullName, email, password);
        navigate('/');
      } else if (mode === 'forgot') {
        const res = await apiRequest<{ message: string; dev_reset_token?: string; note?: string }>(
          '/api/auth/forgot-password',
          { method: 'POST', body: JSON.stringify({ email }) }
        );
        toast(res.message, 'success');
        if (res.dev_reset_token) {
          setResetToken(res.dev_reset_token);
          setDevTokenNotice(`Local dev reset token generated (SMTP unset): ${res.dev_reset_token}`);
        }
        setMode('reset');
      } else if (mode === 'reset') {
        const res = await apiRequest<{ message: string }>('/api/auth/reset-password', {
          method: 'POST',
          body: JSON.stringify({ token: resetToken, new_password: password }),
        });
        toast(res.message, 'success');
        setPassword('');
        setMode('login');
      }
    } catch (err: any) {
      setError(err.message || 'Authentication failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen grid lg:grid-cols-2 bg-slate-50">
      {/* Left positioning panel */}
      <div className="hidden lg:flex flex-col justify-between bg-slate-900 text-white p-12">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <div>
            <div className="text-lg font-bold tracking-tight">CareerSync AI</div>
            <div className="text-xs text-slate-400">Resume Intelligence & Career Platform</div>
          </div>
        </div>

        <div className="max-w-md space-y-6">
          <h1 className="text-4xl font-bold tracking-tight leading-tight">
            A resume you can defend in every interview.
          </h1>
          <p className="text-slate-300 text-sm leading-relaxed">
            Built for students, fresh graduates, and career switchers who want honest analysis instead of opaque scores or invented metrics.
          </p>
          <div className="space-y-3 pt-2">
            {[
              { icon: FileSearch, text: 'Transparent scoring — every point shows the rule, evidence, and fix.' },
              { icon: Target, text: 'Proven vs. Claimed vs. Missing match against any job description.' },
              { icon: Lock, text: 'Evidence Guard blocks invented numbers or skills until you confirm them.' },
              { icon: CheckCircle2, text: 'Interview questions grounded in the exact resume version you submitted.' },
            ].map(({ icon: Icon, text }) => (
              <div key={text} className="flex items-start gap-3 text-sm text-slate-200">
                <Icon className="w-4 h-4 text-blue-400 mt-0.5 shrink-0" />
                <span>{text}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="text-xs text-slate-400">
          No "pass every ATS" claims. Your data is private, exportable, and deletable anytime.
        </div>
      </div>

      {/* Right form panel */}
      <div className="flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md bg-white border border-slate-200 rounded-2xl shadow-sm p-7 sm:p-8">
          <div className="lg:hidden flex items-center gap-2.5 mb-6">
            <div className="w-9 h-9 rounded-xl bg-blue-700 text-white flex items-center justify-center">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <div>
              <div className="font-bold text-slate-900">CareerSync AI</div>
              <div className="text-[11px] text-slate-500">A resume you can defend.</div>
            </div>
          </div>

          <h2 className="text-xl font-bold text-slate-900">
            {mode === 'login' && 'Sign in to your account'}
            {mode === 'register' && 'Create your CareerSync account'}
            {mode === 'forgot' && 'Reset your password'}
            {mode === 'reset' && 'Set a new password'}
          </h2>
          <p className="text-xs text-slate-500 mt-1 mb-6">
            {mode === 'login' && 'Manage your master resume, job matches, and interview prep.'}
            {mode === 'register' && 'Free core analysis and job matching — zero credit card needed.'}
            {mode === 'forgot' && 'Enter your email to generate a secure password reset token.'}
            {mode === 'reset' && 'Enter your reset token and choose a strong new password.'}
          </p>

          {error && (
            <div className="mb-4">
              <NoticeBanner tone="warning">{error}</NoticeBanner>
            </div>
          )}
          {devTokenNotice && mode === 'reset' && (
            <div className="mb-4">
              <NoticeBanner tone="info">{devTokenNotice}</NoticeBanner>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'register' && (
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Full name</label>
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Aarav Sharma"
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500/30"
                />
              </div>
            )}

            {mode !== 'reset' && (
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Email address</label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500/30"
                />
              </div>
            )}

            {mode === 'reset' && (
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Reset token</label>
                <input
                  type="text"
                  required
                  value={resetToken}
                  onChange={(e) => setResetToken(e.target.value)}
                  placeholder="Paste reset token"
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500/30"
                />
              </div>
            )}

            {mode !== 'forgot' && (
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">
                  {mode === 'reset' ? 'New password (min 8 chars)' : 'Password'}
                </label>
                <input
                  type="password"
                  required
                  minLength={mode === 'login' ? 1 : 8}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500/30"
                />
              </div>
            )}

            <Button type="submit" className="w-full" size="lg" loading={loading}>
              {mode === 'login' && 'Sign In'}
              {mode === 'register' && 'Create Account'}
              {mode === 'forgot' && 'Generate Reset Token'}
              {mode === 'reset' && 'Update Password'}
            </Button>
          </form>

          <div className="mt-5 flex flex-col gap-2 text-center text-xs text-slate-600">
            {mode === 'login' && (
              <>
                <button onClick={() => setMode('forgot')} className="text-blue-700 hover:underline">
                  Forgot password?
                </button>
                <div>
                  New here?{' '}
                  <button onClick={() => { setError(''); setMode('register'); }} className="text-blue-700 font-medium hover:underline">
                    Create an account
                  </button>
                </div>
              </>
            )}
            {mode !== 'login' && (
              <button onClick={() => { setError(''); setMode('login'); }} className="text-blue-700 font-medium hover:underline">
                Back to sign in
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}


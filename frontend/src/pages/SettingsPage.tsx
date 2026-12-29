import React, { useEffect, useState } from 'react';
import { ShieldCheck, Download, Trash2, Lock } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { apiRequest } from '../api';
import { useAuth } from '../context/AuthContext';
import { Badge, Button, Card, ConfirmDialog, NoticeBanner, PageHeader } from '../components/ui';

export function SettingsPage() {
  const { logout, toast } = useAuth();
  const navigate = useNavigate();
  const [status, setStatus] = useState<any>(null);
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmDelete, setConfirmDelete] = useState(false);

  useEffect(() => {
    apiRequest('/api/settings/status').then(setStatus).catch(() => {});
  }, []);

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest('/api/auth/change-password', {
        method: 'POST',
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
      });
      setCurrentPassword('');
      setNewPassword('');
      toast('Password updated.', 'success');
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  const handleExport = async () => {
    const data = await apiRequest('/api/auth/export-data');
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'careersync-my-data.json';
    a.click();
    URL.revokeObjectURL(url);
    toast('Downloaded your full data archive.', 'success');
  };

  const handleDeleteAccount = async () => {
    await apiRequest('/api/auth/account', { method: 'DELETE' });
    logout();
    navigate('/auth');
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <PageHeader
        title="Settings, Transparency & Privacy"
        subtitle="Inspect how scoring and AI services run, manage security, and export or delete your data anytime."
      />

      {status && (
        <Card className="p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-emerald-600" /> System & AI Transparency
            </h2>
            <Badge tone={status.llm_enabled ? 'emerald' : 'amber'}>
              {status.llm_enabled ? `LLM Active: ${status.llm_provider}` : 'Deterministic Rule Mode (No LLM Key)'}
            </Badge>
          </div>
          <div className="grid sm:grid-cols-2 gap-3 text-xs">
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
              <div className="text-slate-500">Database Engine</div>
              <div className="font-semibold text-slate-900 mt-0.5 uppercase">{status.database_dialect}</div>
            </div>
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
              <div className="text-slate-500">Password Reset Email (SMTP)</div>
              <div className="font-semibold text-slate-900 mt-0.5">{status.smtp_configured ? 'Configured' : 'Local Dev Token Mode'}</div>
            </div>
          </div>
          {!status.llm_enabled && (
            <NoticeBanner tone="info" title="Running 100% locally with zero API fees:">
              Scoring, Proven/Claimed/Missing matching, Evidence Guard, tailoring rules, and mock feedback work deterministically without an API key.
              Set <code>LLM_PROVIDER</code> and <code>LLM_API_KEY</code> in <code>backend/.env</code> to enable optional LLM rewriting (still protected by Evidence Guard).
            </NoticeBanner>
          )}
          <div>
            <div className="text-xs font-semibold text-slate-700 mb-2">Trust Guarantees</div>
            <ul className="space-y-1.5 text-xs text-slate-600 list-disc pl-4">
              {status.trust_guarantees?.map((g: string, i: number) => <li key={i}>{g}</li>)}
            </ul>
          </div>
        </Card>
      )}

      <Card className="p-6">
        <h2 className="text-sm font-semibold text-slate-900 flex items-center gap-2 mb-4">
          <Lock className="w-4 h-4 text-slate-600" /> Change Password
        </h2>
        <form onSubmit={handlePasswordChange} className="grid sm:grid-cols-3 gap-3 items-end">
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Current password</label>
            <input type="password" required value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg" />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">New password (min 8 chars)</label>
            <input type="password" required minLength={8} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg" />
          </div>
          <Button type="submit" size="md">Update Password</Button>
        </form>
      </Card>

      <Card className="p-6 space-y-4">
        <h2 className="text-sm font-semibold text-slate-900">Your Data & Account Control</h2>
        <div className="flex flex-wrap gap-3">
          <Button variant="outline" onClick={handleExport}>
            <Download className="w-4 h-4" /> Export All My Data (JSON)
          </Button>
          <Button variant="danger" onClick={() => setConfirmDelete(true)}>
            <Trash2 className="w-4 h-4" /> Delete My Account
          </Button>
        </div>
      </Card>

      <ConfirmDialog
        open={confirmDelete}
        title="Permanently Delete Account"
        message="This will erase your profile, uploaded resumes, tailored versions, job matches, interview sessions, and tracked applications. This action cannot be undone."
        confirmLabel="Yes, Delete Everything"
        danger
        onConfirm={handleDeleteAccount}
        onCancel={() => setConfirmDelete(false)}
      />
    </div>
  );
}


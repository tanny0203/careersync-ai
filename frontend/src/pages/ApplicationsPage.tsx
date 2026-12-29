import React, { useEffect, useState } from 'react';
import { Plus, Trash2, BarChart3 } from 'lucide-react';
import { apiRequest } from '../api';
import { useAuth } from '../context/AuthContext';
import { ApplicationRecord, ResumeVersion } from '../types';
import { Badge, Button, Card, LoadingSpinner, PageHeader } from '../components/ui';

const STATUSES = ['Interested', 'Preparing', 'Applied', 'Assessment', 'Interview', 'Selected', 'Rejected', 'On hold'];

export function ApplicationsPage() {
  const { toast } = useAuth();
  const [apps, setApps] = useState<ApplicationRecord[]>([]);
  const [summary, setSummary] = useState<any>({});
  const [versionPerf, setVersionPerf] = useState<any[]>([]);
  const [versions, setVersions] = useState<ResumeVersion[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    company_name: '',
    job_role: '',
    status: 'Applied',
    resume_version_id: '',
    application_date: new Date().toISOString().slice(0, 10),
    interview_date: '',
    follow_up_date: '',
    job_source_url: '',
    notes: '',
  });
  const [loading, setLoading] = useState(true);

  const load = async () => {
    try {
      const [res, vs] = await Promise.all([
        apiRequest<any>('/api/applications'),
        apiRequest<ResumeVersion[]>('/api/resumes/versions/all'),
      ]);
      setApps(res.applications || []);
      setSummary(res.summary || {});
      setVersionPerf(res.version_performance || []);
      setVersions(vs || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest('/api/applications', {
        method: 'POST',
        body: JSON.stringify({
          ...form,
          resume_version_id: form.resume_version_id ? Number(form.resume_version_id) : null,
        }),
      });
      toast('Application tracked!', 'success');
      setShowForm(false);
      setForm({ ...form, company_name: '', job_role: '', notes: '', interview_date: '', follow_up_date: '', job_source_url: '' });
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  const handleStatusChange = async (id: number, status: string) => {
    try {
      await apiRequest(`/api/applications/${id}`, { method: 'PUT', body: JSON.stringify({ status }) });
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  const handleDelete = async (id: number) => {
    await apiRequest(`/api/applications/${id}`, { method: 'DELETE' });
    load();
  };

  if (loading) return <LoadingSpinner label="Loading Applications..." />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Application Tracker"
        subtitle="Link every application to the exact resume version sent so you learn which version actually gets interviews."
        actions={<Button onClick={() => setShowForm(!showForm)}><Plus className="w-4 h-4" /> Add Application</Button>}
      />

      {/* Summary Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
        {[
          { label: 'Total Tracked', val: summary.total ?? 0 },
          { label: 'Submitted', val: summary.submitted ?? 0 },
          { label: 'Interviews', val: summary.interviews ?? 0 },
          { label: 'Selected', val: summary.selected ?? 0 },
          { label: 'Pending Follow-ups', val: summary.pending_follow_ups ?? 0 },
        ].map((kpi) => (
          <Card key={kpi.label} className="p-4">
            <div className="text-[11px] font-medium text-slate-500">{kpi.label}</div>
            <div className="text-2xl font-bold text-slate-900 mt-1">{kpi.val}</div>
          </Card>
        ))}
      </div>

      {showForm && (
        <Card className="p-5">
          <form onSubmit={handleCreate} className="space-y-3">
            <div className="grid sm:grid-cols-3 gap-3">
              <input required placeholder="Company Name" value={form.company_name} onChange={(e) => setForm({ ...form, company_name: e.target.value })} className="px-3 py-2 text-sm border border-slate-300 rounded-lg" />
              <input required placeholder="Job Role" value={form.job_role} onChange={(e) => setForm({ ...form, job_role: e.target.value })} className="px-3 py-2 text-sm border border-slate-300 rounded-lg" />
              <select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })} className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white">
                {STATUSES.map((s) => <option key={s}>{s}</option>)}
              </select>
              <select value={form.resume_version_id} onChange={(e) => setForm({ ...form, resume_version_id: e.target.value })} className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white">
                <option value="">Link Resume Version (recommended)</option>
                {versions.map((v) => <option key={v.id} value={v.id}>v{v.version_number}: {v.label}</option>)}
              </select>
              <input type="date" value={form.application_date} onChange={(e) => setForm({ ...form, application_date: e.target.value })} className="px-3 py-2 text-sm border border-slate-300 rounded-lg" />
              <input placeholder="Application / Job Link" value={form.job_source_url} onChange={(e) => setForm({ ...form, job_source_url: e.target.value })} className="px-3 py-2 text-sm border border-slate-300 rounded-lg" />
              <div>
                <label className="block text-[10px] text-slate-500 mb-0.5">Interview Date</label>
                <input type="date" value={form.interview_date} onChange={(e) => setForm({ ...form, interview_date: e.target.value })} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg" />
              </div>
              <div>
                <label className="block text-[10px] text-slate-500 mb-0.5">Follow-up Date</label>
                <input type="date" value={form.follow_up_date} onChange={(e) => setForm({ ...form, follow_up_date: e.target.value })} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg" />
              </div>
              <input placeholder="Notes" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} className="px-3 py-2 text-sm border border-slate-300 rounded-lg" />
            </div>
            <div className="flex gap-2">
              <Button type="submit" size="sm">Save Application</Button>
              <Button type="button" variant="ghost" size="sm" onClick={() => setShowForm(false)}>Cancel</Button>
            </div>
          </form>
        </Card>
      )}

      {/* Applications Table */}
      <Card className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
            <tr>
              <th className="px-4 py-3 font-semibold">Company & Role</th>
              <th className="px-4 py-3 font-semibold">Resume Version</th>
              <th className="px-4 py-3 font-semibold">Dates</th>
              <th className="px-4 py-3 font-semibold">Status</th>
              <th className="px-4 py-3 font-semibold text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {apps.map((a) => (
              <tr key={a.id} className="hover:bg-slate-50/70">
                <td className="px-4 py-3">
                  <div className="font-semibold text-slate-900">{a.company_name}</div>
                  <div className="text-slate-600">{a.job_role}</div>
                  {a.notes && <div className="text-[11px] text-slate-400 mt-0.5">{a.notes}</div>}
                </td>
                <td className="px-4 py-3">
                  {a.resume_version_label ? <Badge tone="blue">{a.resume_version_label}</Badge> : <span className="text-slate-400">Not linked</span>}
                </td>
                <td className="px-4 py-3 text-slate-600 space-y-0.5">
                  {a.application_date && <div>Applied: {a.application_date}</div>}
                  {a.interview_date && <div className="text-amber-700 font-medium">Interview: {a.interview_date}</div>}
                  {a.follow_up_date && <div>Follow-up: {a.follow_up_date}</div>}
                </td>
                <td className="px-4 py-3">
                  <select
                    value={a.status}
                    onChange={(e) => handleStatusChange(a.id, e.target.value)}
                    className="px-2 py-1 text-xs rounded border border-slate-300 bg-white"
                  >
                    {STATUSES.map((s) => <option key={s}>{s}</option>)}
                  </select>
                </td>
                <td className="px-4 py-3 text-right">
                  <button onClick={() => handleDelete(a.id)} className="p-1.5 text-slate-400 hover:text-rose-600">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </td>
              </tr>
            ))}
            {apps.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-10 text-center text-slate-500">
                  No applications tracked yet. Click “Add Application” to start.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </Card>

      {/* Resume Version Outcome Analytics */}
      {versionPerf.length > 0 && (
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-1.5 mb-3">
            <BarChart3 className="w-4 h-4 text-blue-700" /> Resume Version Performance
          </h3>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {versionPerf.map((vp) => (
              <div key={vp.version_id} className="p-3.5 rounded-lg border border-slate-200 bg-slate-50/60">
                <div className="text-xs font-semibold text-slate-900 truncate">{vp.label}</div>
                <div className="flex gap-2 mt-2 text-[11px]">
                  <Badge tone="slate">{vp.applications} sent</Badge>
                  <Badge tone="amber">{vp.interviews} interviews</Badge>
                  <Badge tone="emerald">{vp.selected} selected</Badge>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}


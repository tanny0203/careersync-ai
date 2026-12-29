import { useEffect, useState } from 'react';
import { Download, RotateCcw, GitCompare, History } from 'lucide-react';
import { apiDownload, apiRequest } from '../api';
import { useAuth } from '../context/AuthContext';
import { ResumeVersion } from '../types';
import { Badge, Button, Card, EmptyState, LoadingSpinner, PageHeader } from '../components/ui';

export function HistoryPage() {
  const { toast } = useAuth();
  const [versions, setVersions] = useState<ResumeVersion[]>([]);
  const [verA, setVerA] = useState<number | null>(null);
  const [verB, setVerB] = useState<number | null>(null);
  const [diff, setDiff] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    try {
      const data = await apiRequest<ResumeVersion[]>('/api/resumes/versions/all');
      setVersions(data);
      if (data.length >= 2) {
        setVerA(data[data.length - 1].id);
        setVerB(data[0].id);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleCompare = async () => {
    if (!verA || !verB || verA === verB) return;
    const res = await apiRequest(`/api/resumes/versions/compare?version_a_id=${verA}&version_b_id=${verB}`);
    setDiff(res);
  };

  const handleRestore = async (v: ResumeVersion) => {
    try {
      await apiRequest(`/api/resumes/versions/${v.id}/restore`, { method: 'POST' });
      toast(`Restored v${v.version_number} as a new snapshot (original master untouched).`, 'success');
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  if (loading) return <LoadingSpinner label="Loading version history..." />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Resume Version Management"
        subtitle="Your original master resume is preserved safely. Compare, restore, or export any past snapshot."
      />

      {versions.length >= 2 && (
        <Card className="p-5 space-y-4">
          <div className="flex flex-wrap items-end gap-3">
            <div className="flex-1 min-w-[200px]">
              <label className="block text-xs font-medium text-slate-700 mb-1">Base Version (A)</label>
              <select value={verA ?? ''} onChange={(e) => setVerA(Number(e.target.value))} className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg bg-white">
                {versions.map((v) => <option key={v.id} value={v.id}>v{v.version_number}: {v.label}</option>)}
              </select>
            </div>
            <div className="flex-1 min-w-[200px]">
              <label className="block text-xs font-medium text-slate-700 mb-1">Compare With (B)</label>
              <select value={verB ?? ''} onChange={(e) => setVerB(Number(e.target.value))} className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg bg-white">
                {versions.map((v) => <option key={v.id} value={v.id}>v{v.version_number}: {v.label}</option>)}
              </select>
            </div>
            <Button size="sm" onClick={handleCompare}><GitCompare className="w-4 h-4" /> Compare Versions</Button>
          </div>

          {diff && (
            <div className="grid sm:grid-cols-4 gap-3 text-xs pt-2 border-t border-slate-100">
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <div className="text-slate-500">Estimated Score Delta</div>
                <div className={`text-lg font-bold ${diff.score_delta >= 0 ? 'text-emerald-700' : 'text-rose-700'}`}>
                  {diff.score_delta >= 0 ? `+${diff.score_delta}` : diff.score_delta} pts
                </div>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <div className="text-slate-500">Word Count</div>
                <div className="text-sm font-semibold text-slate-900 mt-1">{diff.word_count_a} → {diff.word_count_b}</div>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <div className="text-slate-500">Summary Changed</div>
                <div className="text-sm font-semibold text-slate-900 mt-1">{diff.summary_changed ? 'Yes' : 'No'}</div>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <div className="text-slate-500">Skills Delta</div>
                <div className="text-[11px] text-emerald-700">+{diff.skills_added.length} added</div>
                <div className="text-[11px] text-rose-700">-{diff.skills_removed.length} removed</div>
              </div>
            </div>
          )}
        </Card>
      )}

      {versions.length === 0 ? (
        <Card>
          <EmptyState
            icon={History}
            title="No saved versions yet"
            description="Upload a master resume in Resume Analyzer and save tailored snapshots from Resume Builder."
          />
        </Card>
      ) : (
        <div className="space-y-3">
          {versions.map((v) => (
            <Card key={v.id} className="p-4 sm:p-5 flex flex-wrap items-center justify-between gap-4">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-sm font-bold text-slate-900">v{v.version_number}: {v.label}</span>
                  <Badge tone={v.version_type === 'master' ? 'indigo' : v.version_type === 'job_specific' ? 'blue' : 'slate'}>
                    {v.version_type.replace('_', ' ')}
                  </Badge>
                  {v.estimated_score != null && (
                    <Badge tone="emerald">Est. {Math.round(v.estimated_score)}/100</Badge>
                  )}
                </div>
                <div className="text-xs text-slate-500 mt-1">
                  {v.target_company ? `${v.target_company} · ` : ''}{v.target_role ? `${v.target_role} · ` : ''}
                  {new Date(v.created_at).toLocaleString()}
                </div>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button size="sm" variant="outline" onClick={() => apiDownload(`/api/resumes/versions/${v.id}/export?format=pdf`, `${v.label}.pdf`)}>
                  <Download className="w-3.5 h-3.5" /> PDF
                </Button>
                <Button size="sm" variant="outline" onClick={() => apiDownload(`/api/resumes/versions/${v.id}/export?format=docx`, `${v.label}.docx`)}>
                  <Download className="w-3.5 h-3.5" /> DOCX
                </Button>
                <Button size="sm" variant="ghost" onClick={() => handleRestore(v)}>
                  <RotateCcw className="w-3.5 h-3.5" /> Restore Copy
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}


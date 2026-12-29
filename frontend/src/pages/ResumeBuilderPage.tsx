import { useEffect, useState } from 'react';
import {
  Wand2,
  ShieldAlert,
  ShieldCheck,
  Check,
  X,
  Edit3,
  Save,
  Download,
  Eye,
} from 'lucide-react';
import { apiDownload, ApiError, apiRequest } from '../api';
import { useAuth } from '../context/AuthContext';
import {
  FlaggedItem,
  JobDescription,
  ResumeRecord,
  ResumeSuggestion,
  ResumeVersion,
} from '../types';
import {
  Badge,
  Button,
  Card,
  LoadingSpinner,
  NoticeBanner,
  PageHeader,
} from '../components/ui';
import { ResumePreview } from '../components/ResumePreview';

export function ResumeBuilderPage() {
  const { toast } = useAuth();
  const [resumes, setResumes] = useState<ResumeRecord[]>([]);
  const [jobs, setJobs] = useState<JobDescription[]>([]);
  const [resumeId, setResumeId] = useState<number | null>(null);
  const [jobId, setJobId] = useState<number | null>(null);
  const [suggestions, setSuggestions] = useState<ResumeSuggestion[]>([]);
  const [batchId, setBatchId] = useState<string>('');
  const [levelFilter, setLevelFilter] = useState<'all' | 'minor' | 'recommended' | 'advanced'>('all');
  const [sourceNotice, setSourceNotice] = useState<string>('');
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editDraft, setEditDraft] = useState<string>('');
  const [versionLabel, setVersionLabel] = useState('');
  const [committedVersion, setCommittedVersion] = useState<ResumeVersion | null>(null);
  const [showPreview, setShowPreview] = useState(false);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [committing, setCommitting] = useState(false);

  // Evidence Guard confirmation dialog
  const [guardModal, setGuardModal] = useState<{
    suggestion: ResumeSuggestion;
    flagged: FlaggedItem[];
    editedText?: string;
    note: string;
  } | null>(null);

  useEffect(() => {
    Promise.all([
      apiRequest<ResumeRecord[]>('/api/resumes'),
      apiRequest<JobDescription[]>('/api/jobs'),
    ])
      .then(([rs, js]) => {
        setResumes(rs);
        setJobs(js);
        if (rs.length) setResumeId(rs[0].id);
        if (js.length) {
          setJobId(js[0].id);
          setVersionLabel(`${js[0].company ? js[0].company + ' — ' : ''}${js[0].title}`);
        }
      })
      .finally(() => setLoading(false));
  }, []);

  const handleGenerate = async () => {
    if (!resumeId) {
      toast('Upload a master resume first.', 'error');
      return;
    }
    setGenerating(true);
    setCommittedVersion(null);
    try {
      const res = await apiRequest<{
        batch_id: string;
        generation_source: string;
        notice: string | null;
        flagged_count: number;
        suggestions: ResumeSuggestion[];
      }>('/api/tailor/generate', {
        method: 'POST',
        body: JSON.stringify({
          resume_id: resumeId,
          job_description_id: jobId,
          levels: ['minor', 'recommended', 'advanced'],
          use_llm: true,
        }),
      });
      setBatchId(res.batch_id);
      setSuggestions(res.suggestions);
      setSourceNotice(
        res.notice
          ? `Engine: deterministic rules (${res.notice})`
          : `Engine: ${res.generation_source}`
      );
      toast(
        `Generated ${res.suggestions.length} suggestions (${res.flagged_count} flagged by Evidence Guard).`,
        'success'
      );
    } catch (err: any) {
      toast(err.message, 'error');
    } finally {
      setGenerating(false);
    }
  };

  const updateSuggestion = async (
    sug: ResumeSuggestion,
    status: 'pending' | 'accepted' | 'rejected',
    editedContent?: string,
    confirmEvidence = false,
    confirmationNote = ''
  ) => {
    try {
      const updated = await apiRequest<ResumeSuggestion>(`/api/tailor/suggestions/${sug.id}`, {
        method: 'PATCH',
        body: JSON.stringify({
          status,
          edited_content: editedContent,
          confirm_evidence: confirmEvidence,
          confirmation_note: confirmationNote,
        }),
      });
      setSuggestions((prev) => prev.map((s) => (s.id === sug.id ? updated : s)));
      setEditingId(null);
      setGuardModal(null);
      if (status === 'accepted') toast('Suggestion accepted.', 'success');
    } catch (err: any) {
      if (err instanceof ApiError && err.status === 409) {
        const detail = err.detail as { flagged_items?: FlaggedItem[] };
        setGuardModal({
          suggestion: sug,
          flagged: detail?.flagged_items || sug.flagged_items || [],
          editedText: editedContent,
          note: '',
        });
      } else {
        toast(err.message, 'error');
      }
    }
  };

  const handleCommit = async () => {
    if (!resumeId || !versionLabel.trim()) {
      toast('Enter a label for this tailored resume version.', 'error');
      return;
    }
    const targetJob = jobs.find((j) => j.id === jobId);
    setCommitting(true);
    try {
      const res = await apiRequest<{ version: ResumeVersion; applied_count: number }>('/api/tailor/commit', {
        method: 'POST',
        body: JSON.stringify({
          resume_id: resumeId,
          job_description_id: jobId,
          batch_id: batchId || undefined,
          label: versionLabel.trim(),
          target_company: targetJob?.company || '',
          target_role: targetJob?.title || '',
          version_type: jobId ? 'job_specific' : 'improved_master',
        }),
      });
      setCommittedVersion(res.version);
      setShowPreview(true);
      toast(`Saved v${res.version.version_number} with ${res.applied_count} approved change(s). Master untouched!`, 'success');
    } catch (err: any) {
      toast(err.message, 'error');
    } finally {
      setCommitting(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading Resume Builder..." />;

  const selectedResume = resumes.find((r) => r.id === resumeId);
  const filtered = levelFilter === 'all' ? suggestions : suggestions.filter((s) => s.level === levelFilter);
  const acceptedCount = suggestions.filter((s) => s.status === 'accepted').length;

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Resume Tailoring & Evidence Guard"
        subtitle="Generate a job-specific resume for every role. Every new number, placeholder, or skill is blocked until you verify it."
        actions={
          selectedResume && (
            <Button variant="outline" size="sm" onClick={() => setShowPreview(!showPreview)}>
              <Eye className="w-4 h-4" /> {showPreview ? 'Hide Preview' : 'Preview Resume'}
            </Button>
          )
        }
      />

      {/* Controls */}
      <Card className="p-5 space-y-4">
        <div className="grid sm:grid-cols-3 gap-3 items-end">
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Source Master Resume</label>
            <select
              value={resumeId ?? ''}
              onChange={(e) => setResumeId(Number(e.target.value))}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
            >
              {resumes.length === 0 && <option value="">No resume uploaded</option>}
              {resumes.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Target Job Description (optional)</label>
            <select
              value={jobId ?? ''}
              onChange={(e) => {
                const v = e.target.value ? Number(e.target.value) : null;
                setJobId(v);
                const j = jobs.find((x) => x.id === v);
                if (j) setVersionLabel(`${j.company ? j.company + ' — ' : ''}${j.title}`);
              }}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
            >
              <option value="">General Master Improvement</option>
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.title}{j.company ? ` @ ${j.company}` : ''}
                </option>
              ))}
            </select>
          </div>
          <Button onClick={handleGenerate} loading={generating}>
            <Wand2 className="w-4 h-4" /> Generate 3-Level Suggestions
          </Button>
        </div>
        {sourceNotice && <p className="text-[11px] text-slate-500">{sourceNotice}</p>}
      </Card>

      {/* Preview Panel */}
      {showPreview && (committedVersion?.structured_content || selectedResume?.parsed_data) && (
        <Card className="p-5 bg-slate-100/70 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">
                {committedVersion ? `Preview: v${committedVersion.version_number} — ${committedVersion.label}` : 'Current Master Preview'}
              </h3>
              {committedVersion?.estimated_score != null && (
                <p className="text-xs text-slate-600">Estimated Score: {committedVersion.estimated_score}/100</p>
              )}
            </div>
            {committedVersion && (
              <div className="flex gap-2">
                <Button size="sm" variant="outline" onClick={() => apiDownload(`/api/resumes/versions/${committedVersion.id}/export?format=pdf`, `${committedVersion.label}.pdf`)}>
                  <Download className="w-3.5 h-3.5" /> Download PDF
                </Button>
                <Button size="sm" variant="outline" onClick={() => apiDownload(`/api/resumes/versions/${committedVersion.id}/export?format=docx`, `${committedVersion.label}.docx`)}>
                  <Download className="w-3.5 h-3.5" /> Download DOCX
                </Button>
              </div>
            )}
          </div>
          <ResumePreview
            data={committedVersion?.structured_content || selectedResume?.parsed_data || {}}
            fallbackTitle={selectedResume?.title}
          />
        </Card>
      )}

      {/* Suggestions list */}
      {suggestions.length > 0 && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap gap-1.5">
              {(['all', 'minor', 'recommended', 'advanced'] as const).map((lvl) => (
                <button
                  key={lvl}
                  onClick={() => setLevelFilter(lvl)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium capitalize transition-colors ${
                    levelFilter === lvl ? 'bg-slate-900 text-white' : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  {lvl} ({lvl === 'all' ? suggestions.length : suggestions.filter((s) => s.level === lvl).length})
                </button>
              ))}
            </div>
            <div className="flex items-center gap-2">
              <input
                value={versionLabel}
                onChange={(e) => setVersionLabel(e.target.value)}
                placeholder="Version label (e.g., Acme SDE)"
                className="px-3 py-1.5 text-xs border border-slate-300 rounded-lg w-52"
              />
              <Button size="sm" variant="success" disabled={acceptedCount === 0} loading={committing} onClick={handleCommit}>
                Save New Version ({acceptedCount})
              </Button>
            </div>
          </div>

          <div className="space-y-3">
            {filtered.map((s) => {
              const isEditing = editingId === s.id;
              const currentText = s.edited_content ?? s.suggested_content;
              const flagged = s.evidence_status === 'needs_confirmation';

              return (
                <Card
                  key={s.id}
                  className={`p-5 space-y-3 ${
                    s.status === 'accepted'
                      ? 'border-emerald-300 bg-emerald-50/20'
                      : s.status === 'rejected'
                      ? 'opacity-60'
                      : flagged
                      ? 'border-amber-300'
                      : ''
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge tone={s.level === 'minor' ? 'slate' : s.level === 'recommended' ? 'blue' : 'indigo'}>
                        {s.level}
                      </Badge>
                      <Badge tone="slate">{s.section}</Badge>
                      {s.evidence_status === 'clean' && (
                        <Badge tone="emerald"><ShieldCheck className="w-3 h-3" /> Evidence OK</Badge>
                      )}
                      {s.evidence_status === 'needs_confirmation' && (
                        <Badge tone="amber"><ShieldAlert className="w-3 h-3" /> Needs Verification</Badge>
                      )}
                      {s.evidence_status === 'confirmed' && (
                        <Badge tone="blue"><ShieldCheck className="w-3 h-3" /> User Confirmed</Badge>
                      )}
                      <span className="text-sm font-semibold text-slate-900">{s.title}</span>
                    </div>
                    <Badge tone={s.status === 'accepted' ? 'emerald' : s.status === 'rejected' ? 'rose' : 'slate'}>
                      {s.status}
                    </Badge>
                  </div>

                  {/* Original vs Suggested Diff */}
                  <div className="grid md:grid-cols-2 gap-3 text-xs">
                    <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                      <div className="text-[10px] font-bold uppercase text-slate-500 mb-1">Original</div>
                      <p className="text-slate-700 leading-relaxed">{s.original_content}</p>
                    </div>
                    <div className="p-3 rounded-lg bg-blue-50/50 border border-blue-200">
                      <div className="text-[10px] font-bold uppercase text-blue-700 mb-1">Suggested</div>
                      {isEditing ? (
                        <textarea
                          rows={3}
                          value={editDraft}
                          onChange={(e) => setEditDraft(e.target.value)}
                          className="w-full p-2 text-xs border border-blue-300 rounded bg-white"
                        />
                      ) : (
                        <p className="text-slate-900 leading-relaxed">{currentText}</p>
                      )}
                    </div>
                  </div>

                  {s.flagged_items?.length > 0 && s.evidence_status !== 'confirmed' && (
                    <NoticeBanner tone="warning" title="Evidence Guard flagged:">
                      <ul className="list-disc pl-4 mt-1 space-y-0.5">
                        {s.flagged_items.map((f, i) => (
                          <li key={i}><strong>{f.value}:</strong> {f.message}</li>
                        ))}
                      </ul>
                    </NoticeBanner>
                  )}

                  <div className="text-xs text-slate-600 flex flex-col sm:flex-row sm:justify-between gap-2">
                    <div>
                      <strong>Reason:</strong> {s.reason}{' '}
                      <span className="text-slate-500">· Benefit: {s.expected_benefit}</span>
                    </div>
                    <div className="flex items-center gap-1.5 shrink-0">
                      {isEditing ? (
                        <>
                          <Button size="sm" variant="primary" onClick={() => updateSuggestion(s, 'accepted', editDraft)}>
                            <Save className="w-3.5 h-3.5" /> Save & Accept
                          </Button>
                          <Button size="sm" variant="ghost" onClick={() => setEditingId(null)}>Cancel</Button>
                        </>
                      ) : (
                        <>
                          <Button size="sm" variant="success" onClick={() => updateSuggestion(s, 'accepted', s.edited_content ?? undefined)}>
                            <Check className="w-3.5 h-3.5" /> Accept
                          </Button>
                          <Button size="sm" variant="outline" onClick={() => { setEditingId(s.id); setEditDraft(currentText); }}>
                            <Edit3 className="w-3.5 h-3.5" /> Edit
                          </Button>
                          <Button size="sm" variant="ghost" onClick={() => updateSuggestion(s, 'rejected')}>
                            <X className="w-3.5 h-3.5" /> Reject
                          </Button>
                        </>
                      )}
                    </div>
                  </div>
                </Card>
              );
            })}
          </div>
        </div>
      )}

      {/* Evidence Guard Confirmation Modal */}
      {guardModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="bg-white rounded-xl border border-amber-200 shadow-2xl max-w-lg w-full p-6 space-y-4">
            <div className="flex items-start gap-3">
              <div className="w-10 h-10 rounded-xl bg-amber-100 text-amber-700 flex items-center justify-center shrink-0">
                <ShieldAlert className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-900">Evidence Guard Verification Required</h3>
                <p className="text-xs text-slate-600 mt-0.5">
                  This edit introduces details not found in your uploaded master resume. CareerSync never lets invented facts slip into your resume silently.
                </p>
              </div>
            </div>
            <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 text-xs space-y-1">
              {guardModal.flagged.map((f, i) => (
                <div key={i}><strong>[{f.type}] {f.value}:</strong> {f.message}</div>
              ))}
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">
                Optional verification note (e.g., "Measured on local benchmark")
              </label>
              <input
                value={guardModal.note}
                onChange={(e) => setGuardModal({ ...guardModal, note: e.target.value })}
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
                placeholder="How can you defend this in an interview?"
              />
            </div>
            <div className="flex justify-end gap-2">
              <Button variant="outline" size="sm" onClick={() => setGuardModal(null)}>
                Go Back & Edit
              </Button>
              <Button
                variant="primary"
                size="sm"
                onClick={() => updateSuggestion(guardModal.suggestion, 'accepted', guardModal.editedText, true, guardModal.note)}
              >
                I Confirm This Is True
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}


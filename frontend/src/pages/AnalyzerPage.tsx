import React, { useEffect, useState } from 'react';
import { Upload, FileText, RefreshCw, Save, Trash2, AlertCircle } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { apiRequest } from '../api';
import { useAuth } from '../context/AuthContext';
import { ParsedResume, ResumeAnalysisReport, ResumeRecord } from '../types';
import { Badge, Button, Card, ConfirmDialog, LoadingSpinner, NoticeBanner, PageHeader, ScoreRing } from '../components/ui';

const TARGET_FIELDS = [
  'Software Engineer',
  'Backend Developer',
  'Frontend Developer',
  'Full Stack Developer',
  'Data Analyst',
  'AI / ML Engineer',
  'DevOps / Cloud Engineer',
  'QA / Automation Engineer',
];

export function AnalyzerPage() {
  const { toast } = useAuth();
  const [resumes, setResumes] = useState<ResumeRecord[]>([]);
  const [selected, setSelected] = useState<ResumeRecord | null>(null);
  const [analysis, setAnalysis] = useState<ResumeAnalysisReport | null>(null);
  const [parsedDraft, setParsedDraft] = useState<ParsedResume | null>(null);
  const [targetField, setTargetField] = useState('Software Engineer');
  const [pasteMode, setPasteMode] = useState(false);
  const [pasteTitle, setPasteTitle] = useState('My Master Resume');
  const [pasteText, setPasteText] = useState('');
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [syncToProfile, setSyncToProfile] = useState(true);
  const [confirmDeleteId, setConfirmDeleteId] = useState<number | null>(null);

  const loadList = async (pickId?: number) => {
    try {
      const list = await apiRequest<ResumeRecord[]>('/api/resumes');
      setResumes(list);
      const target = pickId ? list.find((r) => r.id === pickId) : list[0];
      if (target) {
        const detail = await apiRequest<{ resume: ResumeRecord; latest_analysis: ResumeAnalysisReport | null }>(
          `/api/resumes/${target.id}`
        );
        setSelected(detail.resume);
        setParsedDraft(detail.resume.parsed_data || {});
        setAnalysis(detail.latest_analysis);
        if (detail.latest_analysis?.target_field) setTargetField(detail.latest_analysis.target_field);
      } else {
        setSelected(null);
        setAnalysis(null);
        setParsedDraft(null);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadList();
  }, []);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append('file', file);
      fd.append('is_master', 'true');
      const res = await apiRequest<{ resume: ResumeRecord; latest_analysis: ResumeAnalysisReport }>(
        '/api/resumes/upload',
        { method: 'POST', body: fd }
      );
      toast('Resume uploaded, parsed, and scored!', 'success');
      await loadList(res.resume.id);
    } catch (err: any) {
      toast(err.message || 'Could not parse file.', 'error');
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const handlePasteSubmit = async () => {
    if (pasteText.trim().length < 30) {
      toast('Please paste at least 30 characters of resume text.', 'error');
      return;
    }
    setUploading(true);
    try {
      const res = await apiRequest<{ resume: ResumeRecord }>('/api/resumes/from-text', {
        method: 'POST',
        body: JSON.stringify({ title: pasteTitle, raw_text: pasteText, is_master: true }),
      });
      setPasteMode(false);
      setPasteText('');
      toast('Resume parsed & analyzed!', 'success');
      await loadList(res.resume.id);
    } catch (err: any) {
      toast(err.message, 'error');
    } finally {
      setUploading(false);
    }
  };

  const handleAnalyze = async () => {
    if (!selected) return;
    setAnalyzing(true);
    try {
      const report = await apiRequest<ResumeAnalysisReport>(`/api/resumes/${selected.id}/analyze`, {
        method: 'POST',
        body: JSON.stringify({ target_field: targetField }),
      });
      setAnalysis(report);
      toast(`Analyzed for ${targetField}: ${report.overall_score}/100 (estimate)`, 'success');
    } catch (err: any) {
      toast(err.message, 'error');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleSaveParsed = async () => {
    if (!selected || !parsedDraft) return;
    try {
      await apiRequest(`/api/resumes/${selected.id}/parsed`, {
        method: 'PUT',
        body: JSON.stringify({ parsed_data: parsedDraft, sync_to_profile: syncToProfile }),
      });
      toast(syncToProfile ? 'Saved edits & synced to Master Profile!' : 'Saved edits to extracted resume.', 'success');
      loadList(selected.id);
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  const handleDelete = async () => {
    if (!confirmDeleteId) return;
    await apiRequest(`/api/resumes/${confirmDeleteId}`, { method: 'DELETE' });
    setConfirmDeleteId(null);
    toast('Resume deleted.', 'info');
    loadList();
  };

  if (loading) return <LoadingSpinner label="Loading Resume Analyzer..." />;

  const chartData = (analysis?.category_scores || []).map((c) => ({
    name: c.label.split(' ')[0],
    full: c.label,
    pct: Math.round((c.score / Math.max(1, c.max_score)) * 100),
  }));

  return (
    <div className="space-y-6">
      <PageHeader
        title="Resume Upload & Transparent Analyzer"
        subtitle="Every score point shows the exact rule, the evidence found in your text, and how to fix it."
        actions={
          <>
            <label className="cursor-pointer inline-flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-lg bg-blue-700 hover:bg-blue-800 text-white transition-colors">
              <Upload className="w-4 h-4" />
              <span>{uploading ? 'Parsing...' : 'Upload PDF / DOCX'}</span>
              <input type="file" accept=".pdf,.docx,.txt" onChange={handleFileUpload} className="hidden" />
            </label>
            <Button variant="outline" onClick={() => setPasteMode(!pasteMode)}>
              <FileText className="w-4 h-4" /> Paste Text
            </Button>
          </>
        }
      />

      {pasteMode && (
        <Card className="p-5 space-y-3">
          <input
            value={pasteTitle}
            onChange={(e) => setPasteTitle(e.target.value)}
            placeholder="Resume Title"
            className="w-full sm:w-80 px-3 py-2 text-sm border border-slate-300 rounded-lg"
          />
          <textarea
            rows={8}
            value={pasteText}
            onChange={(e) => setPasteText(e.target.value)}
            placeholder="Paste your full resume text here (include Summary, Skills, Projects, Experience, Education)..."
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg font-mono text-xs"
          />
          <div className="flex gap-2">
            <Button onClick={handlePasteSubmit} loading={uploading}>Parse & Analyze</Button>
            <Button variant="ghost" onClick={() => setPasteMode(false)}>Cancel</Button>
          </div>
        </Card>
      )}

      {resumes.length > 0 && (
        <div className="flex flex-wrap items-center gap-2">
          {resumes.map((r) => (
            <button
              key={r.id}
              onClick={() => loadList(r.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
                selected?.id === r.id
                  ? 'bg-slate-900 text-white border-slate-900'
                  : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
              }`}
            >
              {r.title} {r.latest_score != null ? `(${Math.round(r.latest_score)})` : ''}
            </button>
          ))}
        </div>
      )}

      {!selected ? (
        <Card className="p-10 text-center">
          <Upload className="w-10 h-10 text-slate-400 mx-auto mb-3" />
          <h3 className="text-base font-semibold text-slate-900">Upload your master resume to start</h3>
          <p className="text-sm text-slate-500 max-w-md mx-auto mt-1">
            Supports PDF and DOCX files (or paste text directly). Scanned image PDFs are clearly flagged instead of silently producing bad results.
          </p>
        </Card>
      ) : (
        <>
          <NoticeBanner tone="info" title="Honest scoring notice:">
            {analysis?.disclaimer || 'Scores are repeatable estimates based on transparent rules — never a guarantee of passing every employer’s ATS.'}
          </NoticeBanner>

          {selected.parsing_warnings?.length > 0 && (
            <NoticeBanner tone="warning" title="Extraction note:">
              {selected.parsing_warnings.join(' · ')}
            </NoticeBanner>
          )}

          {/* Score Header + Chart */}
          {analysis && (
            <div className="grid lg:grid-cols-3 gap-5">
              <Card className="p-6 flex flex-col items-center justify-center text-center">
                <ScoreRing score={analysis.overall_score} label="Estimated Compatibility Score" size={128} />
                <div className="mt-4 w-full space-y-2">
                  <select
                    value={targetField}
                    onChange={(e) => setTargetField(e.target.value)}
                    className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg bg-white"
                  >
                    {TARGET_FIELDS.map((f) => <option key={f}>{f}</option>)}
                  </select>
                  <Button size="sm" className="w-full" onClick={handleAnalyze} loading={analyzing}>
                    <RefreshCw className="w-3.5 h-3.5" /> Re-score for Selected Field
                  </Button>
                  <Button size="sm" variant="ghost" className="w-full text-rose-600 hover:bg-rose-50" onClick={() => setConfirmDeleteId(selected.id)}>
                    <Trash2 className="w-3.5 h-3.5" /> Delete Resume
                  </Button>
                </div>
              </Card>

              <Card className="p-5 lg:col-span-2">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-sm font-semibold text-slate-900">10-Category Breakdown (%)</h3>
                  <Badge tone="slate">{analysis.scoring_method}</Badge>
                </div>
                <div className="h-56 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData} margin={{ top: 5, right: 10, left: -18, bottom: 0 }}>
                      <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                      <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                      <Tooltip formatter={(val: number) => [`${val}%`, 'Score']} />
                      <Bar dataKey="pct" radius={[4, 4, 0, 0]}>
                        {chartData.map((entry, idx) => (
                          <Cell key={idx} fill={entry.pct >= 75 ? '#059669' : entry.pct >= 55 ? '#d97706' : '#dc2626'} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>
            </div>
          )}

          {/* Rule-by-rule transparency table */}
          {analysis && (
            <Card className="overflow-hidden">
              <div className="px-5 py-4 border-b border-slate-100">
                <h3 className="text-sm font-semibold text-slate-900">Rule-by-Rule Explanation (Rule · Evidence · Fix · Why It Matters)</h3>
              </div>
              <div className="divide-y divide-slate-100">
                {analysis.category_scores.map((cat) => {
                  const pct = (cat.score / Math.max(1, cat.max_score)) * 100;
                  return (
                    <div key={cat.key} className="p-4 sm:px-5 space-y-1.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-sm font-semibold text-slate-900">{cat.label}</span>
                        <Badge tone={pct >= 75 ? 'emerald' : pct >= 55 ? 'amber' : 'rose'}>
                          {cat.score} / {cat.max_score}
                        </Badge>
                      </div>
                      <p className="text-xs text-slate-500"><strong>Rule:</strong> {cat.rule}</p>
                      <p className="text-xs text-slate-800"><strong>Evidence:</strong> {cat.evidence}</p>
                      <p className="text-xs text-blue-800"><strong>Fix:</strong> {cat.fix}</p>
                      <p className="text-[11px] text-slate-500 italic">Why it matters: {cat.why_it_matters}</p>
                    </div>
                  );
                })}
              </div>
            </Card>
          )}

          {/* Diagnostics */}
          {analysis && (
            <div className="grid md:grid-cols-2 gap-4">
              <Card className="p-5 space-y-2.5">
                <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-1.5">
                  <AlertCircle className="w-4 h-4 text-amber-600" /> Weak Descriptions & Typos
                </h3>
                {analysis.spelling_grammar_issues.map((t, i) => (
                  <div key={i} className="text-xs p-2.5 rounded bg-rose-50 border border-rose-200/70 text-rose-900">
                    {t.message}
                  </div>
                ))}
                {analysis.weak_descriptions.map((w, i) => (
                  <div key={i} className="text-xs p-2.5 rounded bg-amber-50 border border-amber-200/70 text-amber-900">
                    <div className="font-medium">“{w.text}”</div>
                    <div className="mt-0.5 text-amber-800">{w.suggestion}</div>
                  </div>
                ))}
                {analysis.spelling_grammar_issues.length === 0 && analysis.weak_descriptions.length === 0 && (
                  <p className="text-xs text-emerald-700">No common typos or vague phrases flagged!</p>
                )}
              </Card>

              <Card className="p-5 space-y-2.5">
                <h3 className="text-sm font-semibold text-slate-900">Formatting, Missing Sections & Repetition</h3>
                {analysis.missing_sections.length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    <span className="text-xs text-slate-600 mr-1">Missing sections:</span>
                    {analysis.missing_sections.map((m) => <Badge key={m} tone="rose">{m}</Badge>)}
                  </div>
                )}
                {analysis.formatting_issues.map((f, i) => (
                  <div key={i} className="text-xs p-2 rounded bg-slate-50 border border-slate-200 text-slate-700">{f}</div>
                ))}
                {analysis.repeated_content.map((r, i) => (
                  <div key={i} className="text-xs p-2 rounded bg-amber-50 border border-amber-200/70 text-amber-900">
                    Repeated: {r.text} (×{r.count})
                  </div>
                ))}
                {analysis.missing_sections.length === 0 && analysis.formatting_issues.length === 0 && analysis.repeated_content.length === 0 && (
                  <p className="text-xs text-emerald-700">Clean structure with no repetition flags.</p>
                )}
              </Card>
            </div>
          )}

          {/* Editable Extracted Content */}
          {parsedDraft && (
            <Card className="p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="text-sm font-semibold text-slate-900">Editable Extracted Resume Data</h3>
                  <p className="text-xs text-slate-500">Fix any parsing slips below so job matching and tailoring use accurate verified info.</p>
                </div>
                <div className="flex items-center gap-3">
                  <label className="flex items-center gap-1.5 text-xs text-slate-700">
                    <input type="checkbox" checked={syncToProfile} onChange={(e) => setSyncToProfile(e.target.checked)} />
                    Sync to Master Profile
                  </label>
                  <Button size="sm" onClick={handleSaveParsed}><Save className="w-3.5 h-3.5" /> Save Edits</Button>
                </div>
              </div>
              <div className="grid sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Detected Name</label>
                  <input
                    value={parsedDraft.contact?.name || ''}
                    onChange={(e) => setParsedDraft({ ...parsedDraft, contact: { ...parsedDraft.contact, name: e.target.value } })}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Skills (comma-separated)</label>
                  <input
                    value={(parsedDraft.skills || []).join(', ')}
                    onChange={(e) => setParsedDraft({ ...parsedDraft, skills: e.target.value.split(',').map((s) => s.trim()).filter(Boolean) })}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Summary</label>
                <textarea
                  rows={3}
                  value={parsedDraft.summary || ''}
                  onChange={(e) => setParsedDraft({ ...parsedDraft, summary: e.target.value })}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
                />
              </div>
            </Card>
          )}
        </>
      )}

      <ConfirmDialog
        open={confirmDeleteId !== null}
        title="Delete Resume"
        message="This removes the uploaded resume, its analyses, and saved versions permanently. Continue?"
        confirmLabel="Delete"
        danger
        onConfirm={handleDelete}
        onCancel={() => setConfirmDeleteId(null)}
      />
    </div>
  );
}


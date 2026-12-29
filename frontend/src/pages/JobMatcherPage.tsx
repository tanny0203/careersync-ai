import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Target, CheckCircle2, AlertTriangle, XCircle, Upload, Wand2, Map } from 'lucide-react';
import { apiRequest } from '../api';
import { useAuth } from '../context/AuthContext';
import { JobDescription, JobMatchResult, ResumeRecord } from '../types';
import { Badge, Button, Card, LoadingSpinner, NoticeBanner, PageHeader, ScoreRing } from '../components/ui';

export function JobMatcherPage() {
  const { toast } = useAuth();
  const [resumes, setResumes] = useState<ResumeRecord[]>([]);
  const [jobs, setJobs] = useState<JobDescription[]>([]);
  const [selectedResumeId, setSelectedResumeId] = useState<number | null>(null);
  const [selectedJob, setSelectedJob] = useState<JobDescription | null>(null);
  const [match, setMatch] = useState<JobMatchResult | null>(null);
  const [title, setTitle] = useState('');
  const [company, setCompany] = useState('');
  const [jdText, setJdText] = useState('');
  const [loading, setLoading] = useState(true);
  const [matching, setMatching] = useState(false);

  const load = async () => {
    try {
      const [resList, jobList] = await Promise.all([
        apiRequest<ResumeRecord[]>('/api/resumes'),
        apiRequest<JobDescription[]>('/api/jobs'),
      ]);
      setResumes(resList);
      setJobs(jobList);
      if (resList.length && !selectedResumeId) setSelectedResumeId(resList[0].id);
      if (jobList.length && !selectedJob) {
        setSelectedJob(jobList[0]);
        setMatch(jobList[0].latest_match || null);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleAnalyzeAndMatch = async () => {
    if (jdText.trim().length < 30) {
      toast('Please paste a job description (at least 30 characters).', 'error');
      return;
    }
    if (!selectedResumeId) {
      toast('Upload a resume first in Resume Analyzer.', 'error');
      return;
    }
    setMatching(true);
    try {
      const jd = await apiRequest<JobDescription>('/api/jobs', {
        method: 'POST',
        body: JSON.stringify({ title: title || undefined, company: company || undefined, raw_text: jdText }),
      });
      const res = await apiRequest<{ match: JobMatchResult; job: JobDescription }>('/api/jobs/match', {
        method: 'POST',
        body: JSON.stringify({ resume_id: selectedResumeId, job_description_id: jd.id }),
      });
      setSelectedJob(res.job);
      setMatch(res.match);
      setTitle('');
      setCompany('');
      setJdText('');
      toast(`Match complete: ${Math.round(res.match.compatibility_score)}% estimated fit.`, 'success');
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    } finally {
      setMatching(false);
    }
  };

  const handleUploadJd = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append('file', file);
    try {
      const jd = await apiRequest<JobDescription>('/api/jobs/upload', { method: 'POST', body: fd });
      setJobs((prev) => [jd, ...prev]);
      setSelectedJob(jd);
      if (selectedResumeId) {
        const res = await apiRequest<{ match: JobMatchResult }>('/api/jobs/match', {
          method: 'POST',
          body: JSON.stringify({ resume_id: selectedResumeId, job_description_id: jd.id }),
        });
        setMatch(res.match);
      }
      toast('Job description uploaded and matched!', 'success');
    } catch (err: any) {
      toast(err.message, 'error');
    } finally {
      e.target.value = '';
    }
  };

  const runExistingMatch = async (jd: JobDescription) => {
    setSelectedJob(jd);
    if (!selectedResumeId) {
      setMatch(jd.latest_match || null);
      return;
    }
    setMatching(true);
    try {
      const res = await apiRequest<{ match: JobMatchResult }>('/api/jobs/match', {
        method: 'POST',
        body: JSON.stringify({ resume_id: selectedResumeId, job_description_id: jd.id }),
      });
      setMatch(res.match);
    } finally {
      setMatching(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading Job Matcher..." />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Job Description Matcher"
        subtitle="See exactly what you can PROVE (used in projects/experience), what you only CLAIM (listed only), and what is MISSING."
        actions={
          <label className="cursor-pointer inline-flex items-center gap-2 px-3.5 py-2 text-xs font-medium rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-700">
            <Upload className="w-3.5 h-3.5" /> Upload JD File
            <input type="file" accept=".pdf,.docx,.txt" onChange={handleUploadJd} className="hidden" />
          </label>
        }
      />

      {/* Input Card */}
      <Card className="p-5 space-y-3">
        <div className="grid sm:grid-cols-3 gap-3">
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Compare with Resume</label>
            <select
              value={selectedResumeId ?? ''}
              onChange={(e) => setSelectedResumeId(Number(e.target.value))}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
            >
              {resumes.length === 0 && <option value="">No resume uploaded yet</option>}
              {resumes.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Job Title (optional)</label>
            <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Auto-detected from JD" className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg" />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Company (optional)</label>
            <input value={company} onChange={(e) => setCompany(e.target.value)} placeholder="Auto-detected if listed" className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg" />
          </div>
        </div>
        <textarea
          rows={5}
          value={jdText}
          onChange={(e) => setJdText(e.target.value)}
          placeholder="Paste the complete job description here (requirements, preferred skills, responsibilities)..."
          className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
        />
        <Button onClick={handleAnalyzeAndMatch} loading={matching}>
          <Target className="w-4 h-4" /> Analyze JD & Run Proven / Claimed / Missing Check
        </Button>
      </Card>

      {/* Saved JDs Selector */}
      {jobs.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {jobs.map((j) => (
            <button
              key={j.id}
              onClick={() => runExistingMatch(j)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
                selectedJob?.id === j.id ? 'bg-slate-900 text-white border-slate-900' : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
              }`}
            >
              {j.title}{j.company ? ` @ ${j.company}` : ''}
            </button>
          ))}
        </div>
      )}

      {match && selectedJob && (
        <div className="space-y-5">
          {/* Summary */}
          <Card className="p-6">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
              <div className="flex items-center gap-5">
                <ScoreRing score={match.compatibility_score} label="Estimated Fit" size={112} />
                <div className="space-y-1.5">
                  <h2 className="text-lg font-bold text-slate-900">
                    {selectedJob.title} {selectedJob.company && <span className="font-normal text-slate-500">at {selectedJob.company}</span>}
                  </h2>
                  <p className="text-xs text-slate-600 max-w-xl leading-relaxed">{match.explanation}</p>
                  <div className="flex flex-wrap gap-2 pt-1">
                    <Badge tone="emerald">{match.proven_skills.length} Proven</Badge>
                    <Badge tone="amber">{match.claimed_skills.length} Claimed Only</Badge>
                    <Badge tone="rose">{match.missing_skills.length} Missing</Badge>
                    <Badge tone="blue">{Math.round(match.proven_score)}% Proven Coverage</Badge>
                  </div>
                </div>
              </div>
              <div className="flex flex-col gap-2 shrink-0">
                <Link to="/builder">
                  <Button size="sm" className="w-full"><Wand2 className="w-3.5 h-3.5" /> Tailor Resume for This JD</Button>
                </Link>
                <Link to="/skill-gap">
                  <Button size="sm" variant="outline" className="w-full"><Map className="w-3.5 h-3.5" /> View Skill Gap Roadmap</Button>
                </Link>
              </div>
            </div>
          </Card>

          {/* THE CORE DIFFERENTIATOR: Proven vs Claimed vs Missing */}
          <div className="grid lg:grid-cols-3 gap-4">
            <Card className="p-5 border-t-4 border-t-emerald-500">
              <h3 className="text-sm font-semibold text-emerald-900 flex items-center gap-1.5 mb-3">
                <CheckCircle2 className="w-4 h-4 text-emerald-600" /> Proven ({match.proven_skills.length})
              </h3>
              <p className="text-[11px] text-slate-500 mb-3">Backed by actual project, internship, or certification evidence.</p>
              <div className="space-y-2.5">
                {match.proven_skills.map((p) => (
                  <div key={p.skill} className="p-2.5 rounded-lg bg-emerald-50/70 border border-emerald-200/70">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-emerald-900">{p.skill}</span>
                      <Badge tone="emerald">{p.importance}</Badge>
                    </div>
                    {p.evidence[0] && (
                      <p className="text-[11px] text-emerald-800 mt-1 leading-snug">
                        <strong>{p.evidence[0].source}:</strong> {p.evidence[0].excerpt}
                      </p>
                    )}
                  </div>
                ))}
                {match.proven_skills.length === 0 && <p className="text-xs text-slate-500">No JD skills proven in project/experience bullets yet.</p>}
              </div>
            </Card>

            <Card className="p-5 border-t-4 border-t-amber-500">
              <h3 className="text-sm font-semibold text-amber-900 flex items-center gap-1.5 mb-3">
                <AlertTriangle className="w-4 h-4 text-amber-600" /> Claimed Only ({match.claimed_skills.length})
              </h3>
              <p className="text-[11px] text-slate-500 mb-3">Listed in your skills section, but not yet shown inside a project or job bullet.</p>
              <div className="space-y-2.5">
                {match.claimed_skills.map((c) => (
                  <div key={c.skill} className="p-2.5 rounded-lg bg-amber-50/70 border border-amber-200/70">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-amber-900">{c.skill}</span>
                      <Badge tone="amber">{c.importance}</Badge>
                    </div>
                    <p className="text-[11px] text-amber-800 mt-1">{c.reason}</p>
                  </div>
                ))}
                {match.claimed_skills.length === 0 && <p className="text-xs text-emerald-700">Great — none of your matched skills are bare claims!</p>}
              </div>
            </Card>

            <Card className="p-5 border-t-4 border-t-rose-500">
              <h3 className="text-sm font-semibold text-rose-900 flex items-center gap-1.5 mb-3">
                <XCircle className="w-4 h-4 text-rose-600" /> Missing ({match.missing_skills.length})
              </h3>
              <p className="text-[11px] text-slate-500 mb-3">Never assumed just because they appear in the JD. Learn & build proof first.</p>
              <div className="space-y-2">
                {match.missing_skills.map((m) => (
                  <div key={m.skill} className="p-2.5 rounded-lg bg-rose-50/70 border border-rose-200/70 flex items-center justify-between">
                    <span className="text-xs font-semibold text-rose-900">{m.skill}</span>
                    <Badge tone={m.importance === 'essential' ? 'rose' : 'slate'}>{m.importance}</Badge>
                  </div>
                ))}
                {match.missing_skills.length === 0 && <p className="text-xs text-emerald-700">No missing skills detected!</p>}
              </div>
            </Card>
          </div>

          {/* Qualification gaps & relevant projects */}
          <div className="grid md:grid-cols-2 gap-4">
            <Card className="p-5 space-y-2.5">
              <h3 className="text-sm font-semibold text-slate-900">Most Relevant Projects & Experience</h3>
              {match.relevant_projects.map((p) => (
                <div key={p.title} className="text-xs p-2.5 rounded bg-slate-50 border border-slate-200 flex justify-between gap-2">
                  <div>
                    <div className="font-semibold text-slate-900">{p.title}</div>
                    <div className="text-slate-500">Matches: {p.matched_skills.join(', ') || 'context'}</div>
                  </div>
                  <Badge tone="blue">{Math.round(p.relevance_score)}%</Badge>
                </div>
              ))}
              {match.relevant_experience.map((e, i) => (
                <div key={i} className="text-xs p-2.5 rounded bg-slate-50 border border-slate-200 flex justify-between gap-2">
                  <div>
                    <div className="font-semibold text-slate-900">{e.role} @ {e.company}</div>
                    <div className="text-slate-500">Matches: {e.matched_skills.join(', ') || 'context'}</div>
                  </div>
                  <Badge tone="indigo">{Math.round(e.relevance_score)}%</Badge>
                </div>
              ))}
              {match.relevant_projects.length === 0 && match.relevant_experience.length === 0 && (
                <p className="text-xs text-slate-500">Add projects in your Master Profile to surface relevant proof.</p>
              )}
            </Card>

            <Card className="p-5 space-y-2.5">
              <h3 className="text-sm font-semibold text-slate-900">Qualification Gaps & Requirement Tiers</h3>
              {match.qualification_gaps.map((g, i) => (
                <NoticeBanner key={i} tone="warning">{g}</NoticeBanner>
              ))}
              <div className="text-xs space-y-1.5 pt-1">
                <div><strong>Essential:</strong> {(selectedJob.extracted_data?.requirements_breakdown?.essential || []).map((s) => s.name).join(', ') || '—'}</div>
                <div><strong>Preferred:</strong> {(selectedJob.extracted_data?.requirements_breakdown?.preferred || []).map((s) => s.name).join(', ') || '—'}</div>
                <div><strong>Additional:</strong> {(selectedJob.extracted_data?.requirements_breakdown?.additional || []).map((s) => s.name).join(', ') || '—'}</div>
                <div><strong>Experience asked:</strong> {selectedJob.extracted_data?.experience_requirement || 'Not specified'}</div>
              </div>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}


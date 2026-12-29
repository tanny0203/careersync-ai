import { useEffect, useState } from 'react';
import { Mic, Play, Sparkles, Send } from 'lucide-react';
import { apiRequest } from '../api';
import { useAuth } from '../context/AuthContext';
import {
  InterviewQuestion,
  InterviewResponse,
  InterviewSession,
  JobDescription,
  ResumeRecord,
  ResumeVersion,
} from '../types';
import { Badge, Button, Card, LoadingSpinner, NoticeBanner, PageHeader, ScoreRing } from '../components/ui';

const CAT_LABELS: Record<string, string> = {
  resume_based: 'Resume-Based',
  technical: 'Technical',
  hr: 'HR & Behavioral',
  project_cross: 'Project Cross-Q',
  job_specific: 'Job-Specific',
};

export function InterviewPage() {
  const { toast } = useAuth();
  const [resumes, setResumes] = useState<ResumeRecord[]>([]);
  const [versions, setVersions] = useState<ResumeVersion[]>([]);
  const [jobs, setJobs] = useState<JobDescription[]>([]);
  const [questions, setQuestions] = useState<InterviewQuestion[]>([]);
  const [readiness, setReadiness] = useState<any>(null);
  const [resumeId, setResumeId] = useState<number | null>(null);
  const [versionId, setVersionId] = useState<number | null>(null);
  const [jobId, setJobId] = useState<number | null>(null);
  const [difficulty, setDifficulty] = useState('mixed');
  const [catFilter, setCatFilter] = useState<string>('all');
  const [activeSession, setActiveSession] = useState<InterviewSession | null>(null);
  const [sessionQuestions, setSessionQuestions] = useState<InterviewQuestion[]>([]);
  const [sessionResponses, setSessionResponses] = useState<Record<number, InterviewResponse>>({});
  const [qIndex, setQIndex] = useState(0);
  const [answerText, setAnswerText] = useState('');
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [showSample, setShowSample] = useState<number | null>(null);

  const load = async () => {
    try {
      const [rs, vs, js, qs, rd] = await Promise.all([
        apiRequest<ResumeRecord[]>('/api/resumes'),
        apiRequest<ResumeVersion[]>('/api/resumes/versions/all'),
        apiRequest<JobDescription[]>('/api/jobs'),
        apiRequest<InterviewQuestion[]>('/api/interviews/questions'),
        apiRequest<any>('/api/interviews/readiness'),
      ]);
      setResumes(rs);
      setVersions(vs);
      setJobs(js);
      setQuestions(qs);
      setReadiness(rd);
      if (rs.length && !resumeId) setResumeId(rs[0].id);
      if (vs.length && !versionId) setVersionId(vs[0].id);
      if (js.length && !jobId) setJobId(js[0].id);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleGenerate = async () => {
    if (!resumeId) {
      toast('Upload a resume first in Resume Analyzer.', 'error');
      return;
    }
    setGenerating(true);
    try {
      const created = await apiRequest<InterviewQuestion[]>('/api/interviews/generate', {
        method: 'POST',
        body: JSON.stringify({
          resume_id: resumeId,
          resume_version_id: versionId,
          job_description_id: jobId,
          difficulty,
          count_per_category: 3,
        }),
      });
      toast(`Generated ${created.length} claim-grounded questions!`, 'success');
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    } finally {
      setGenerating(false);
    }
  };

  const startMock = async () => {
    try {
      const res = await apiRequest<{ session: InterviewSession; questions: InterviewQuestion[] }>('/api/interviews/sessions', {
        method: 'POST',
        body: JSON.stringify({
          title: `Mock Interview (${difficulty})`,
          mode: 'mock',
          difficulty,
          resume_version_id: versionId,
          job_description_id: jobId,
          question_ids: filteredQuestions.slice(0, 6).map((q) => q.id),
        }),
      });
      setActiveSession(res.session);
      setSessionQuestions(res.questions);
      setSessionResponses({});
      setQIndex(0);
      setAnswerText('');
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  const submitAnswer = async () => {
    if (!activeSession || !sessionQuestions[qIndex] || answerText.trim().length < 5) return;
    const q = sessionQuestions[qIndex];
    setSubmitting(true);
    try {
      const res = await apiRequest<{ response: InterviewResponse; session: InterviewSession; readiness: any }>(
        `/api/interviews/sessions/${activeSession.id}/answer`,
        { method: 'POST', body: JSON.stringify({ question_id: q.id, answer_text: answerText }) }
      );
      setSessionResponses((prev) => ({ ...prev, [q.id]: res.response }));
      setActiveSession(res.session);
      setReadiness(res.readiness);
      toast(`Practice score: ${res.response.overall_score}/100`, 'success');
    } catch (err: any) {
      toast(err.message, 'error');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading Interview Preparation..." />;

  const filteredQuestions = catFilter === 'all' ? questions : questions.filter((q) => q.category === catFilter);
  const currentQ = sessionQuestions[qIndex];
  const currentResp = currentQ ? sessionResponses[currentQ.id] : undefined;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Claim-Grounded Interview Preparation"
        subtitle="Questions come straight from the projects, internships, and claims in the exact resume version you choose."
        actions={
          questions.length > 0 && !activeSession && (
            <Button onClick={startMock} variant="secondary">
              <Play className="w-4 h-4" /> Start Mock Interview
            </Button>
          )
        }
      />

      {/* Readiness & Controls */}
      <div className="grid lg:grid-cols-4 gap-4">
        <Card className="p-5 flex flex-col items-center justify-center text-center">
          <ScoreRing score={readiness?.readiness_score ?? 0} label="Practice Readiness" size={100} />
          <p className="text-[11px] font-medium text-slate-600 mt-1">{readiness?.band || 'Early prep stage'}</p>
          <p className="text-[10px] text-slate-400 mt-1">Internal practice estimate only — not an employer rating.</p>
        </Card>

        <Card className="p-5 lg:col-span-3 space-y-4">
          <div className="grid sm:grid-cols-4 gap-3 items-end">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Resume Version</label>
              <select value={versionId ?? ''} onChange={(e) => setVersionId(e.target.value ? Number(e.target.value) : null)} className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg bg-white">
                <option value="">Latest Master</option>
                {versions.map((v) => <option key={v.id} value={v.id}>v{v.version_number}: {v.label}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Target JD</label>
              <select value={jobId ?? ''} onChange={(e) => setJobId(e.target.value ? Number(e.target.value) : null)} className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg bg-white">
                <option value="">General</option>
                {jobs.map((j) => <option key={j.id} value={j.id}>{j.title}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Difficulty</label>
              <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg bg-white">
                <option value="mixed">Mixed</option>
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </select>
            </div>
            <Button onClick={handleGenerate} loading={generating} size="sm">
              <Sparkles className="w-4 h-4" /> Generate Questions
            </Button>
          </div>
          <NoticeBanner tone="info">
            Every question cites the exact resume claim or JD line being probed so you can defend what you sent.
          </NoticeBanner>
        </Card>
      </div>

      {/* Active Mock Interview Mode */}
      {activeSession && currentQ && (
        <Card className="p-6 border-2 border-blue-200 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Badge tone="blue"><Mic className="w-3 h-3" /> Mock Q{qIndex + 1} / {sessionQuestions.length}</Badge>
              <Badge tone="slate">{CAT_LABELS[currentQ.category] || currentQ.category}</Badge>
              <Badge tone="amber">{currentQ.difficulty}</Badge>
            </div>
            <Button size="sm" variant="ghost" onClick={() => setActiveSession(null)}>Exit Mock Mode</Button>
          </div>

          <h3 className="text-base font-bold text-slate-900">{currentQ.question}</h3>
          <p className="text-xs text-slate-500 bg-slate-50 px-3 py-1.5 rounded border border-slate-200">
            <strong>Probing claim:</strong> {currentQ.source_claim}
          </p>

          <textarea
            rows={4}
            value={answerText}
            onChange={(e) => setAnswerText(e.target.value)}
            placeholder="Write your answer as you would speak it in the interview (use context → your actions → trade-off/result)..."
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
          />
          <div className="flex flex-wrap items-center justify-between gap-2">
            <Button onClick={submitAnswer} loading={submitting}><Send className="w-4 h-4" /> Submit & Get Feedback</Button>
            <div className="flex gap-2">
              <Button variant="outline" size="sm" disabled={qIndex === 0} onClick={() => { setQIndex(qIndex - 1); setAnswerText(''); }}>Previous</Button>
              <Button variant="outline" size="sm" disabled={qIndex >= sessionQuestions.length - 1} onClick={() => { setQIndex(qIndex + 1); setAnswerText(''); }}>Next Question</Button>
            </div>
          </div>

          {currentResp && (
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2.5">
              <div className="flex flex-wrap gap-2">
                <Badge tone="blue">Overall: {currentResp.overall_score}</Badge>
                <Badge tone="emerald">Communication: {currentResp.communication_score}</Badge>
                <Badge tone="indigo">Structure: {currentResp.structure_score}</Badge>
                <Badge tone="amber">Technical: {currentResp.technical_score}</Badge>
              </div>
              <p className="text-xs text-slate-700">{currentResp.feedback.summary}</p>
              <div className="grid sm:grid-cols-2 gap-3 text-xs">
                <div>
                  <strong className="text-emerald-800">Strengths:</strong>
                  <ul className="list-disc pl-4 mt-1 text-slate-700 space-y-0.5">
                    {currentResp.feedback.strengths.map((s, i) => <li key={i}>{s}</li>)}
                  </ul>
                </div>
                <div>
                  <strong className="text-amber-800">Improvements:</strong>
                  <ul className="list-disc pl-4 mt-1 text-slate-700 space-y-0.5">
                    {currentResp.feedback.improvements.map((s, i) => <li key={i}>{s}</li>)}
                  </ul>
                </div>
              </div>
              <div className="text-[11px] text-slate-500">Suggested approach: {currentQ.suggested_answer}</div>
            </div>
          )}
        </Card>
      )}

      {/* Question Bank */}
      <div className="flex flex-wrap gap-1.5">
        {['all', 'resume_based', 'project_cross', 'technical', 'hr', 'job_specific'].map((c) => (
          <button
            key={c}
            onClick={() => setCatFilter(c)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium ${
              catFilter === c ? 'bg-slate-900 text-white' : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
            }`}
          >
            {c === 'all' ? `All (${questions.length})` : `${CAT_LABELS[c]} (${questions.filter((q) => q.category === c).length})`}
          </button>
        ))}
      </div>

      <div className="space-y-3">
        {filteredQuestions.map((q) => (
          <Card key={q.id} className="p-4 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-1.5">
                <Badge tone="blue">{CAT_LABELS[q.category] || q.category}</Badge>
                <Badge tone={q.difficulty === 'advanced' ? 'rose' : q.difficulty === 'intermediate' ? 'amber' : 'emerald'}>
                  {q.difficulty}
                </Badge>
              </div>
              <button
                onClick={() => setShowSample(showSample === q.id ? null : q.id)}
                className="text-xs font-medium text-blue-700 hover:underline"
              >
                {showSample === q.id ? 'Hide guidance' : 'Show suggested answer'}
              </button>
            </div>
            <p className="text-sm font-semibold text-slate-900">{q.question}</p>
            <p className="text-[11px] text-slate-500"><strong>Grounded in:</strong> {q.source_claim}</p>
            {showSample === q.id && (
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs space-y-1 text-slate-700">
                <div><strong>Suggested approach:</strong> {q.suggested_answer}</div>
                <div className="text-slate-500"><strong>Why interviewers ask:</strong> {q.explanation}</div>
              </div>
            )}
          </Card>
        ))}
        {filteredQuestions.length === 0 && (
          <Card className="p-8 text-center text-sm text-slate-500">
            Click <strong>Generate Questions</strong> above to create personalized questions from your resume and target JD.
          </Card>
        )}
      </div>
    </div>
  );
}


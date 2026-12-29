import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckSquare, Square, ExternalLink, Map, Wrench } from 'lucide-react';
import { apiRequest } from '../api';
import { useAuth } from '../context/AuthContext';
import { SkillGapReport } from '../types';
import { Badge, Button, Card, EmptyState, LoadingSpinner, PageHeader } from '../components/ui';

export function SkillGapPage() {
  const { toast } = useAuth();
  const [reports, setReports] = useState<SkillGapReport[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    try {
      const data = await apiRequest<SkillGapReport[]>('/api/jobs/skill-gaps');
      setReports(data);
      if (data.length && !selectedId) setSelectedId(data[0].id);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const toggle = async (gap: SkillGapReport, skill: string, completed: boolean) => {
    try {
      const updated = await apiRequest<SkillGapReport>(`/api/jobs/skill-gaps/${gap.id}/toggle`, {
        method: 'PATCH',
        body: JSON.stringify({ skill, completed }),
      });
      setReports((prev) =>
        prev.map((r) => (r.id === gap.id ? { ...updated, job_title: r.job_title, company: r.company } : r))
      );
      toast(completed ? `Marked '${skill}' complete!` : `Unmarked '${skill}'.`, 'success');
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  if (loading) return <LoadingSpinner label="Loading skill gap roadmaps..." />;

  const active = reports.find((r) => r.id === selectedId) || reports[0];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Skill Gap Analysis & Improvement Roadmap"
        subtitle="Turn missing or claimed-only skills into small, buildable portfolio projects — prioritized so you aren't overwhelmed."
      />

      {!active ? (
        <Card>
          <EmptyState
            icon={Map}
            title="No skill gap report yet"
            description="Match your resume against a job description first. CareerSync will automatically build a focused improvement roadmap."
            action={<Link to="/matcher"><Button>Go to Job Matcher</Button></Link>}
          />
        </Card>
      ) : (
        <>
          <div className="flex flex-wrap gap-2">
            {reports.map((r) => (
              <button
                key={r.id}
                onClick={() => setSelectedId(r.id)}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium border ${
                  active.id === r.id ? 'bg-slate-900 text-white border-slate-900' : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
                }`}
              >
                {r.job_title} ({Math.round(r.progress_percent)}%)
              </button>
            ))}
          </div>

          <Card className="p-5">
            <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
              <div>
                <h2 className="text-base font-bold text-slate-900">{active.job_title} {active.company ? `@ ${active.company}` : ''}</h2>
                <p className="text-xs text-slate-500">
                  {active.possessed_skills.length} proven · {active.needs_improvement.length} claimed (needs proof) · {active.missing_skills.length} missing
                </p>
              </div>
              <Badge tone="blue">{Math.round(active.progress_percent)}% Complete</Badge>
            </div>
            <div className="w-full h-2.5 bg-slate-100 rounded-full overflow-hidden">
              <div className="h-full bg-blue-700 rounded-full transition-all" style={{ width: `${active.progress_percent}%` }} />
            </div>
          </Card>

          {/* Prioritized Roadmap */}
          <div className="space-y-3">
            {active.roadmap.map((item) => (
              <Card key={item.skill} className={`p-5 ${item.completed ? 'bg-emerald-50/30 border-emerald-200' : ''}`}>
                <div className="flex items-start justify-between gap-3">
                  <button
                    onClick={() => toggle(active, item.skill, !item.completed)}
                    className="flex items-center gap-2.5 text-left"
                  >
                    {item.completed ? (
                      <CheckSquare className="w-5 h-5 text-emerald-600 shrink-0" />
                    ) : (
                      <Square className="w-5 h-5 text-slate-400 shrink-0" />
                    )}
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className={`text-sm font-semibold ${item.completed ? 'line-through text-slate-500' : 'text-slate-900'}`}>
                          {item.skill}
                        </span>
                        <Badge tone={item.priority === 'high' ? 'rose' : item.priority === 'medium' ? 'amber' : 'slate'}>
                          {item.priority} priority
                        </Badge>
                        <Badge tone={item.gap_type === 'claimed_needs_proof' ? 'amber' : 'blue'}>
                          {item.gap_type === 'claimed_needs_proof' ? 'Prove existing claim' : 'Missing skill'}
                        </Badge>
                      </div>
                    </div>
                  </button>
                </div>

                <div className="grid md:grid-cols-2 gap-4 mt-4 text-xs">
                  <div>
                    <div className="font-semibold text-slate-700 mb-1">Focus Topics</div>
                    <ul className="list-disc pl-4 text-slate-600 space-y-0.5">
                      {item.topics.map((t, i) => <li key={i}>{t}</li>)}
                    </ul>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                    <div className="font-semibold text-slate-800 flex items-center gap-1.5 mb-1">
                      <Wrench className="w-3.5 h-3.5 text-blue-700" /> Mini-Project to Turn Gap Into Proof
                    </div>
                    <p className="text-slate-600 leading-relaxed">{item.mini_project}</p>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2 mt-3">
                  {item.resources.map((res, i) => (
                    <a
                      key={i}
                      href={res.url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-xs font-medium text-blue-700 bg-blue-50 border border-blue-200 px-2.5 py-1 rounded-full hover:bg-blue-100"
                    >
                      {res.title} ({res.type}) <ExternalLink className="w-3 h-3" />
                    </a>
                  ))}
                  {item.certifications[0] && (
                    <span className="text-[11px] text-slate-500">Cert note: {item.certifications[0]}</span>
                  )}
                </div>
              </Card>
            ))}
          </div>
        </>
      )}
    </div>
  );
}


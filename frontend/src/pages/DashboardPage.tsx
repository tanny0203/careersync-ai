import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  FileUp,
  FileSearch,
  Target,
  Wand2,
  Mic,
  Briefcase,
  ArrowRight,
  Calendar,
  Compass,
  Clock,
} from 'lucide-react';
import { apiRequest } from '../api';
import { Badge, Card, LoadingSpinner, PageHeader, ScoreRing } from '../components/ui';

interface DashboardData {
  user: { full_name: string };
  profile_completion: number;
  latest_score: number | null;
  latest_score_field: string | null;
  resumes_count: number;
  versions_count: number;
  recent_analyses: { id: number; target_field: string; overall_score: number; created_at: string }[];
  recent_matches: {
    id: number;
    job_title: string;
    company: string;
    compatibility_score: number;
    proven_count: number;
    claimed_count: number;
    missing_count: number;
  }[];
  applications_overview: { total: number; applied: number; interviews: number; selected: number; pending_follow_ups: number };
  upcoming_interviews: { id: number; company_name: string; job_role: string; interview_date: string }[];
  skill_progress: number;
  activities: { id: number; action: string; details: string; created_at: string }[];
  headline: string;
  experience_level: string;
}

interface RoleRec {
  role: string;
  fit_score: number;
  level_hint: string;
  matched_skills: string[];
  skills_to_build: string[];
  reasons: string[];
}

export function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [recs, setRecs] = useState<RoleRec[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      apiRequest<DashboardData>('/api/dashboard'),
      apiRequest<{ recommendations: RoleRec[] }>('/api/recommendations'),
    ])
      .then(([dash, recRes]) => {
        setData(dash);
        setRecs(recRes.recommendations || []);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading || !data) return <LoadingSpinner label="Loading your career dashboard..." />;

  const quickActions = [
    { to: '/analyzer', label: 'Upload Resume', icon: FileUp, desc: 'Parse PDF/DOCX & inspect score' },
    { to: '/analyzer', label: 'Analyze Resume', icon: FileSearch, desc: 'Transparent 10-rule report' },
    { to: '/matcher', label: 'Match Job Description', icon: Target, desc: 'Proven / Claimed / Missing' },
    { to: '/builder', label: 'Tailor Resume', icon: Wand2, desc: 'Evidence-guarded suggestions' },
    { to: '/interview', label: 'Practice Interview', icon: Mic, desc: 'Questions from your claims' },
    { to: '/applications', label: 'Track Applications', icon: Briefcase, desc: 'Versions & outcome stats' },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome back, ${data.user.full_name.split(' ')[0]}`}
        subtitle={`${data.headline || data.experience_level || 'Build a resume you can defend.'} · One master resume, tailored versions, defensible interviews.`}
      />

      {/* Top KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="p-5 flex items-center justify-between">
          <div>
            <p className="text-xs font-medium text-slate-500">Latest Resume Score</p>
            <p className="text-2xl font-bold text-slate-900 mt-1">
              {data.latest_score !== null ? `${Math.round(data.latest_score)}/100` : '—'}
            </p>
            <p className="text-[11px] text-slate-500 mt-0.5">
              {data.latest_score_field || 'Estimate · Upload to analyze'}
            </p>
          </div>
          <ScoreRing score={data.latest_score ?? 0} size={64} />
        </Card>

        <Card className="p-5">
          <p className="text-xs font-medium text-slate-500">Profile Completion</p>
          <p className="text-2xl font-bold text-slate-900 mt-1">{data.profile_completion}%</p>
          <div className="w-full h-2 bg-slate-100 rounded-full mt-3 overflow-hidden">
            <div className="h-full bg-blue-700 rounded-full transition-all" style={{ width: `${data.profile_completion}%` }} />
          </div>
          <Link to="/profile" className="inline-flex items-center gap-1 text-[11px] font-medium text-blue-700 mt-2 hover:underline">
            Complete master profile <ArrowRight className="w-3 h-3" />
          </Link>
        </Card>

        <Card className="p-5">
          <p className="text-xs font-medium text-slate-500">Applications Overview</p>
          <p className="text-2xl font-bold text-slate-900 mt-1">{data.applications_overview.total}</p>
          <div className="flex flex-wrap gap-1.5 mt-2">
            <Badge tone="blue">{data.applications_overview.applied} applied</Badge>
            <Badge tone="amber">{data.applications_overview.interviews} interviews</Badge>
            <Badge tone="emerald">{data.applications_overview.selected} selected</Badge>
          </div>
        </Card>

        <Card className="p-5">
          <p className="text-xs font-medium text-slate-500">Skill Roadmap Progress</p>
          <p className="text-2xl font-bold text-slate-900 mt-1">{Math.round(data.skill_progress)}%</p>
          <p className="text-[11px] text-slate-500 mt-1">
            {data.resumes_count} master · {data.versions_count} saved version(s)
          </p>
          <Link to="/skill-gap" className="inline-flex items-center gap-1 text-[11px] font-medium text-blue-700 mt-2 hover:underline">
            Open roadmap <ArrowRight className="w-3 h-3" />
          </Link>
        </Card>
      </div>

      {/* Quick Actions */}
      <div>
        <h2 className="text-sm font-semibold text-slate-900 mb-3">Quick actions</h2>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
          {quickActions.map(({ to, label, icon: Icon, desc }) => (
            <Link
              key={label}
              to={to}
              className="group bg-white border border-slate-200 rounded-xl p-3.5 hover:border-blue-300 hover:shadow-sm transition-all"
            >
              <div className="w-8 h-8 rounded-lg bg-blue-50 text-blue-700 flex items-center justify-center mb-2.5 group-hover:bg-blue-700 group-hover:text-white transition-colors">
                <Icon className="w-4 h-4" />
              </div>
              <div className="text-xs font-semibold text-slate-900">{label}</div>
              <div className="text-[11px] text-slate-500 mt-0.5 leading-snug">{desc}</div>
            </Link>
          ))}
        </div>
      </div>

      <div className="grid lg:grid-cols-3 gap-5">
        {/* Recent Job Matches */}
        <Card className="p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-slate-900">Recent Job Matches (Proven / Claimed / Missing)</h2>
            <Link to="/matcher" className="text-xs font-medium text-blue-700 hover:underline">Match new JD</Link>
          </div>
          {data.recent_matches.length === 0 ? (
            <p className="text-xs text-slate-500 py-6 text-center">
              No job matches yet. Paste a job description in Job Matcher to see what you can prove vs. only claim.
            </p>
          ) : (
            <div className="divide-y divide-slate-100">
              {data.recent_matches.map((m) => (
                <div key={m.id} className="py-3 flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="text-sm font-semibold text-slate-900">{m.job_title}</div>
                    <div className="text-xs text-slate-500">{m.company || 'Company not specified'}</div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge tone="emerald">{m.proven_count} proven</Badge>
                    <Badge tone="amber">{m.claimed_count} claimed</Badge>
                    <Badge tone="rose">{m.missing_count} missing</Badge>
                    <span className="text-sm font-bold text-slate-900 ml-2">{Math.round(m.compatibility_score)}%</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>

        {/* Upcoming Interviews */}
        <Card className="p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-slate-900 flex items-center gap-1.5">
              <Calendar className="w-4 h-4 text-blue-700" /> Upcoming Interviews
            </h2>
          </div>
          {data.upcoming_interviews.length === 0 ? (
            <p className="text-xs text-slate-500 py-6 text-center">
              No interview dates scheduled yet. Add them in Applications to stay ready.
            </p>
          ) : (
            <div className="space-y-2.5">
              {data.upcoming_interviews.map((iv) => (
                <div key={iv.id} className="p-3 rounded-lg bg-slate-50 border border-slate-200/70">
                  <div className="text-xs font-semibold text-slate-900">{iv.job_role}</div>
                  <div className="text-[11px] text-slate-500">{iv.company_name} · {iv.interview_date}</div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      {/* Role Recommendations + Activity */}
      <div className="grid lg:grid-cols-3 gap-5">
        <Card className="p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-slate-900 flex items-center gap-1.5">
              <Compass className="w-4 h-4 text-blue-700" /> Recommended Career Directions
            </h2>
            <span className="text-[11px] text-slate-500">Skills + education + experience + interests</span>
          </div>
          <div className="grid sm:grid-cols-2 gap-3">
            {recs.slice(0, 4).map((r) => (
              <div key={r.role} className="border border-slate-200 rounded-lg p-3.5 hover:border-blue-200 transition-colors">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-semibold text-slate-900">{r.role}</span>
                  <Badge tone={r.fit_score >= 65 ? 'emerald' : 'blue'}>{Math.round(r.fit_score)}% fit</Badge>
                </div>
                <p className="text-[11px] text-slate-500 mt-1">{r.reasons[0]}</p>
                {r.skills_to_build.length > 0 && (
                  <p className="text-[11px] text-amber-700 mt-2">
                    Build next: {r.skills_to_build.join(', ')}
                  </p>
                )}
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-5">
          <h2 className="text-sm font-semibold text-slate-900 flex items-center gap-1.5 mb-3">
            <Clock className="w-4 h-4 text-slate-500" /> Recent Activity
          </h2>
          {data.activities.length === 0 ? (
            <p className="text-xs text-slate-500 py-6 text-center">No activity logged yet.</p>
          ) : (
            <ul className="space-y-2.5">
              {data.activities.slice(0, 6).map((act) => (
                <li key={act.id} className="text-xs border-l-2 border-slate-200 pl-3 py-0.5">
                  <div className="text-slate-800 font-medium">{act.action}</div>
                  <div className="text-[11px] text-slate-400">
                    {new Date(act.created_at).toLocaleString()}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}


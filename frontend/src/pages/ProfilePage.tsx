import { useEffect, useState } from 'react';
import { Plus, Trash2, Save, Layers } from 'lucide-react';
import { apiRequest } from '../api';
import { useAuth } from '../context/AuthContext';
import { CareerProfile, CertificationItem, EducationItem, ExperienceItem, ProjectItem, SkillItem, UserProfile } from '../types';
import { Badge, Button, Card, LoadingSpinner, PageHeader } from '../components/ui';

type Tab = 'overview' | 'education' | 'skills' | 'experience' | 'projects' | 'certifications' | 'directions';

export function ProfilePage() {
  const { toast } = useAuth();
  const [tab, setTab] = useState<Tab>('overview');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [completion, setCompletion] = useState(0);
  const [fullName, setFullName] = useState('');
  const [profile, setProfile] = useState<Partial<UserProfile>>({});
  const [preferredRolesText, setPreferredRolesText] = useState('');
  const [preferredLocsText, setPreferredLocsText] = useState('');
  const [interestsText, setInterestsText] = useState('');
  const [education, setEducation] = useState<EducationItem[]>([]);
  const [skills, setSkills] = useState<SkillItem[]>([]);
  const [experience, setExperience] = useState<ExperienceItem[]>([]);
  const [projects, setProjects] = useState<ProjectItem[]>([]);
  const [certifications, setCertifications] = useState<CertificationItem[]>([]);
  const [careerProfiles, setCareerProfiles] = useState<CareerProfile[]>([]);

  // Form drafts
  const [eduForm, setEduForm] = useState({ institution: '', degree: '', field_of_study: '', end_year: '', grade: '' });
  const [skillForm, setSkillForm] = useState({ name: '', category: 'technical', proficiency: 'intermediate' });
  const [expForm, setExpForm] = useState({ company: '', role: '', employment_type: 'Internship', start_date: '', end_date: '', bullets: '' });
  const [projForm, setProjForm] = useState({ title: '', tech_stack: '', description: '', bullets: '', repo_url: '' });
  const [certForm, setCertForm] = useState({ name: '', issuer: '', issue_date: '' });
  const [cpForm, setCpForm] = useState({ name: '', target_role: '', priority_skills: '', summary_focus: '' });

  const load = async () => {
    try {
      const res = await apiRequest<any>('/api/profile');
      setFullName(res.user.full_name || '');
      setProfile(res.profile || {});
      setPreferredRolesText((res.profile?.preferred_roles || []).join(', '));
      setPreferredLocsText((res.profile?.preferred_locations || []).join(', '));
      setInterestsText((res.profile?.career_interests || []).join(', '));
      setCompletion(res.completion_percent || 0);
      setEducation(res.education || []);
      setSkills(res.skills || []);
      setExperience(res.experience || []);
      setProjects(res.projects || []);
      setCertifications(res.certifications || []);
      setCareerProfiles(res.career_profiles || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const saveOverview = async () => {
    setSaving(true);
    try {
      await apiRequest('/api/profile', {
        method: 'PUT',
        body: JSON.stringify({
          full_name: fullName,
          phone: profile.phone || '',
          location: profile.location || '',
          headline: profile.headline || '',
          summary: profile.summary || '',
          linkedin_url: profile.linkedin_url || '',
          github_url: profile.github_url || '',
          portfolio_url: profile.portfolio_url || '',
          experience_level: profile.experience_level || 'Fresher / Student',
          preferred_roles: preferredRolesText.split(',').map((s) => s.trim()).filter(Boolean),
          preferred_locations: preferredLocsText.split(',').map((s) => s.trim()).filter(Boolean),
          career_interests: interestsText.split(',').map((s) => s.trim()).filter(Boolean),
        }),
      });
      toast('Master profile saved.', 'success');
      load();
    } catch (e: any) {
      toast(e.message, 'error');
    } finally {
      setSaving(false);
    }
  };

  const addItem = async (path: string, body: unknown, onClear: () => void) => {
    try {
      await apiRequest(path, { method: 'POST', body: JSON.stringify(body) });
      onClear();
      toast('Saved to master profile.', 'success');
      load();
    } catch (e: any) {
      toast(e.message, 'error');
    }
  };

  const deleteItem = async (path: string) => {
    try {
      await apiRequest(path, { method: 'DELETE' });
      load();
    } catch (e: any) {
      toast(e.message, 'error');
    }
  };

  if (loading) return <LoadingSpinner label="Loading master career profile..." />;

  const tabs: { key: Tab; label: string }[] = [
    { key: 'overview', label: 'Details & Preferences' },
    { key: 'skills', label: `Skills (${skills.length})` },
    { key: 'projects', label: `Projects (${projects.length})` },
    { key: 'experience', label: `Experience (${experience.length})` },
    { key: 'education', label: `Education (${education.length})` },
    { key: 'certifications', label: `Certifications (${certifications.length})` },
    { key: 'directions', label: `Career Profiles (${careerProfiles.length})` },
  ];

  return (
    <div className="space-y-5">
      <PageHeader
        title="My Master Career Profile"
        subtitle="Maintain reusable, verified facts once — tailor unlimited resumes from here."
        actions={<Badge tone="blue">{completion}% Complete</Badge>}
      />

      <div className="flex flex-wrap gap-1.5 border-b border-slate-200 pb-2">
        {tabs.map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={`px-3 py-1.5 text-xs font-medium rounded-lg transition-colors ${
              tab === t.key ? 'bg-blue-700 text-white' : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'overview' && (
        <Card className="p-6 space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <Field label="Full Name" value={fullName} onChange={setFullName} />
            <Field label="Phone" value={profile.phone || ''} onChange={(v) => setProfile({ ...profile, phone: v })} />
            <Field label="Location" value={profile.location || ''} onChange={(v) => setProfile({ ...profile, location: v })} placeholder="Bengaluru, India" />
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Experience Level</label>
              <select
                value={profile.experience_level || 'Fresher / Student'}
                onChange={(e) => setProfile({ ...profile, experience_level: e.target.value })}
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
              >
                <option>Fresher / Student</option>
                <option>0–1 Years</option>
                <option>1–3 Years</option>
                <option>3–5 Years</option>
                <option>5+ Years</option>
              </select>
            </div>
            <Field label="Headline" value={profile.headline || ''} onChange={(v) => setProfile({ ...profile, headline: v })} placeholder="Final-year CS Student | Python & React" />
            <Field label="LinkedIn URL" value={profile.linkedin_url || ''} onChange={(v) => setProfile({ ...profile, linkedin_url: v })} />
            <Field label="GitHub URL" value={profile.github_url || ''} onChange={(v) => setProfile({ ...profile, github_url: v })} />
            <Field label="Portfolio URL" value={profile.portfolio_url || ''} onChange={(v) => setProfile({ ...profile, portfolio_url: v })} />
            <Field label="Preferred Job Roles (comma-separated)" value={preferredRolesText} onChange={setPreferredRolesText} placeholder="Backend Developer, Full Stack Developer" />
            <Field label="Preferred Locations (comma-separated)" value={preferredLocsText} onChange={setPreferredLocsText} placeholder="Bengaluru, Pune, Remote" />
          </div>
          <Field label="Career Interests (comma-separated)" value={interestsText} onChange={setInterestsText} placeholder="Web APIs, Data Engineering, AI Applications" />
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Master Summary</label>
            <textarea
              rows={3}
              value={profile.summary || ''}
              onChange={(e) => setProfile({ ...profile, summary: e.target.value })}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
          </div>
          <div className="flex justify-end">
            <Button onClick={saveOverview} loading={saving}>
              <Save className="w-4 h-4" /> Save Master Profile
            </Button>
          </div>
        </Card>
      )}

      {tab === 'skills' && (
        <Card className="p-6 space-y-5">
          <div className="grid sm:grid-cols-4 gap-3 items-end">
            <Field label="Skill name" value={skillForm.name} onChange={(v) => setSkillForm({ ...skillForm, name: v })} placeholder="e.g., Python" />
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Category</label>
              <select value={skillForm.category} onChange={(e) => setSkillForm({ ...skillForm, category: e.target.value })} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white">
                <option value="technical">Technical</option>
                <option value="tool">Tool / Platform</option>
                <option value="soft">Soft Skill</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Proficiency</label>
              <select value={skillForm.proficiency} onChange={(e) => setSkillForm({ ...skillForm, proficiency: e.target.value })} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white">
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </select>
            </div>
            <Button onClick={() => skillForm.name.trim() && addItem('/api/profile/skills', skillForm, () => setSkillForm({ ...skillForm, name: '' }))}>
              <Plus className="w-4 h-4" /> Add Skill
            </Button>
          </div>
          <div className="flex flex-wrap gap-2">
            {skills.map((s) => (
              <span key={s.id} className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium bg-slate-100 border border-slate-200 text-slate-800">
                {s.name}
                <span className="text-[10px] text-slate-500">({s.proficiency})</span>
                <button onClick={() => deleteItem(`/api/profile/skills/${s.id}`)} className="text-slate-400 hover:text-rose-600">
                  <Trash2 className="w-3 h-3" />
                </button>
              </span>
            ))}
            {skills.length === 0 && <p className="text-xs text-slate-500">No skills added yet.</p>}
          </div>
        </Card>
      )}

      {tab === 'projects' && (
        <Card className="p-6 space-y-5">
          <p className="text-xs text-slate-500">Projects are primary evidence for students and fresh graduates — include the exact stack and what you personally built.</p>
          <div className="grid sm:grid-cols-2 gap-3">
            <Field label="Project Title" value={projForm.title} onChange={(v) => setProjForm({ ...projForm, title: v })} placeholder="Smart Library Tracker" />
            <Field label="Tech Stack (comma-separated)" value={projForm.tech_stack} onChange={(v) => setProjForm({ ...projForm, tech_stack: v })} placeholder="React, FastAPI, PostgreSQL" />
            <Field label="Repo URL" value={projForm.repo_url} onChange={(v) => setProjForm({ ...projForm, repo_url: v })} />
            <Field label="Short Description" value={projForm.description} onChange={(v) => setProjForm({ ...projForm, description: v })} />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Key Bullets (one per line)</label>
            <textarea rows={3} value={projForm.bullets} onChange={(e) => setProjForm({ ...projForm, bullets: e.target.value })} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg" />
          </div>
          <Button onClick={() => projForm.title.trim() && addItem('/api/profile/projects', {
            title: projForm.title,
            tech_stack: projForm.tech_stack.split(',').map((s) => s.trim()).filter(Boolean),
            description: projForm.description,
            bullets: projForm.bullets.split('\n').map((s) => s.trim()).filter(Boolean),
            repo_url: projForm.repo_url,
          }, () => setProjForm({ title: '', tech_stack: '', description: '', bullets: '', repo_url: '' }))}>
            <Plus className="w-4 h-4" /> Add Project
          </Button>
          <div className="space-y-3 pt-2">
            {projects.map((p) => (
              <div key={p.id} className="p-4 rounded-lg border border-slate-200 flex justify-between gap-3">
                <div>
                  <div className="text-sm font-semibold text-slate-900">{p.title}</div>
                  {p.tech_stack?.length > 0 && <div className="text-xs text-blue-700 mt-0.5">{p.tech_stack.join(', ')}</div>}
                  <ul className="list-disc pl-4 mt-1.5 text-xs text-slate-600 space-y-0.5">
                    {p.bullets?.map((b, i) => <li key={i}>{b}</li>)}
                  </ul>
                </div>
                <button onClick={() => deleteItem(`/api/profile/projects/${p.id}`)} className="text-slate-400 hover:text-rose-600 self-start">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </Card>
      )}

      {tab === 'experience' && (
        <Card className="p-6 space-y-5">
          <div className="grid sm:grid-cols-3 gap-3">
            <Field label="Role / Title" value={expForm.role} onChange={(v) => setExpForm({ ...expForm, role: v })} />
            <Field label="Company" value={expForm.company} onChange={(v) => setExpForm({ ...expForm, company: v })} />
            <Field label="Type" value={expForm.employment_type} onChange={(v) => setExpForm({ ...expForm, employment_type: v })} />
            <Field label="Start Date" value={expForm.start_date} onChange={(v) => setExpForm({ ...expForm, start_date: v })} placeholder="May 2026" />
            <Field label="End Date" value={expForm.end_date} onChange={(v) => setExpForm({ ...expForm, end_date: v })} placeholder="Jul 2026" />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Bullets (one per line)</label>
            <textarea rows={3} value={expForm.bullets} onChange={(e) => setExpForm({ ...expForm, bullets: e.target.value })} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg" />
          </div>
          <Button onClick={() => expForm.company.trim() && expForm.role.trim() && addItem('/api/profile/experience', {
            ...expForm,
            bullets: expForm.bullets.split('\n').map((s) => s.trim()).filter(Boolean),
          }, () => setExpForm({ company: '', role: '', employment_type: 'Internship', start_date: '', end_date: '', bullets: '' }))}>
            <Plus className="w-4 h-4" /> Add Experience
          </Button>
          <div className="space-y-3">
            {experience.map((e) => (
              <div key={e.id} className="p-4 rounded-lg border border-slate-200 flex justify-between gap-3">
                <div>
                  <div className="text-sm font-semibold text-slate-900">{e.role} — {e.company}</div>
                  <div className="text-xs text-slate-500">{e.employment_type} · {e.start_date} {e.end_date ? `to ${e.end_date}` : ''}</div>
                  <ul className="list-disc pl-4 mt-1.5 text-xs text-slate-600 space-y-0.5">
                    {e.bullets?.map((b, i) => <li key={i}>{b}</li>)}
                  </ul>
                </div>
                <button onClick={() => deleteItem(`/api/profile/experience/${e.id}`)} className="text-slate-400 hover:text-rose-600 self-start">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </Card>
      )}

      {tab === 'education' && (
        <Card className="p-6 space-y-5">
          <div className="grid sm:grid-cols-3 gap-3">
            <Field label="Degree" value={eduForm.degree} onChange={(v) => setEduForm({ ...eduForm, degree: v })} placeholder="B.Tech in CSE" />
            <Field label="Institution" value={eduForm.institution} onChange={(v) => setEduForm({ ...eduForm, institution: v })} />
            <Field label="Field of Study" value={eduForm.field_of_study} onChange={(v) => setEduForm({ ...eduForm, field_of_study: v })} />
            <Field label="Graduation Year" value={eduForm.end_year} onChange={(v) => setEduForm({ ...eduForm, end_year: v })} placeholder="2027" />
            <Field label="CGPA / Grade" value={eduForm.grade} onChange={(v) => setEduForm({ ...eduForm, grade: v })} placeholder="8.6/10" />
          </div>
          <Button onClick={() => eduForm.institution.trim() && eduForm.degree.trim() && addItem('/api/profile/education', eduForm, () => setEduForm({ institution: '', degree: '', field_of_study: '', end_year: '', grade: '' }))}>
            <Plus className="w-4 h-4" /> Add Education
          </Button>
          <div className="space-y-2.5">
            {education.map((ed) => (
              <div key={ed.id} className="p-3.5 rounded-lg border border-slate-200 flex justify-between items-center">
                <div>
                  <div className="text-sm font-semibold text-slate-900">{ed.degree}</div>
                  <div className="text-xs text-slate-500">{ed.institution} {ed.end_year ? `· ${ed.end_year}` : ''} {ed.grade ? `· ${ed.grade}` : ''}</div>
                </div>
                <button onClick={() => deleteItem(`/api/profile/education/${ed.id}`)} className="text-slate-400 hover:text-rose-600"><Trash2 className="w-4 h-4" /></button>
              </div>
            ))}
          </div>
        </Card>
      )}

      {tab === 'certifications' && (
        <Card className="p-6 space-y-5">
          <div className="grid sm:grid-cols-3 gap-3 items-end">
            <Field label="Certification Name" value={certForm.name} onChange={(v) => setCertForm({ ...certForm, name: v })} />
            <Field label="Issuer" value={certForm.issuer} onChange={(v) => setCertForm({ ...certForm, issuer: v })} />
            <Field label="Issue Date" value={certForm.issue_date} onChange={(v) => setCertForm({ ...certForm, issue_date: v })} placeholder="2026" />
          </div>
          <Button onClick={() => certForm.name.trim() && addItem('/api/profile/certifications', certForm, () => setCertForm({ name: '', issuer: '', issue_date: '' }))}>
            <Plus className="w-4 h-4" /> Add Certification
          </Button>
          <div className="space-y-2">
            {certifications.map((c) => (
              <div key={c.id} className="p-3.5 rounded-lg border border-slate-200 flex justify-between items-center">
                <div className="text-xs">
                  <span className="font-semibold text-slate-900">{c.name}</span>
                  <span className="text-slate-500"> {c.issuer ? `— ${c.issuer}` : ''} {c.issue_date ? `(${c.issue_date})` : ''}</span>
                </div>
                <button onClick={() => deleteItem(`/api/profile/certifications/${c.id}`)} className="text-slate-400 hover:text-rose-600"><Trash2 className="w-4 h-4" /></button>
              </div>
            ))}
          </div>
        </Card>
      )}

      {tab === 'directions' && (
        <Card className="p-6 space-y-5">
          <p className="text-xs text-slate-600 flex items-center gap-1.5">
            <Layers className="w-4 h-4 text-blue-700" />
            Maintain separate career directions (e.g., Python Developer, Data Analyst, AI/ML Engineer).
          </p>
          <div className="grid sm:grid-cols-2 gap-3">
            <Field label="Profile Name" value={cpForm.name} onChange={(v) => setCpForm({ ...cpForm, name: v })} placeholder="Backend Python Track" />
            <Field label="Target Role" value={cpForm.target_role} onChange={(v) => setCpForm({ ...cpForm, target_role: v })} placeholder="Python Developer" />
            <Field label="Priority Skills (comma-separated)" value={cpForm.priority_skills} onChange={(v) => setCpForm({ ...cpForm, priority_skills: v })} placeholder="Python, FastAPI, PostgreSQL" />
            <Field label="Summary Focus" value={cpForm.summary_focus} onChange={(v) => setCpForm({ ...cpForm, summary_focus: v })} />
          </div>
          <Button onClick={() => cpForm.name.trim() && addItem('/api/profile/career-profiles', {
            name: cpForm.name,
            target_role: cpForm.target_role,
            priority_skills: cpForm.priority_skills.split(',').map((s) => s.trim()).filter(Boolean),
            summary_focus: cpForm.summary_focus,
          }, () => setCpForm({ name: '', target_role: '', priority_skills: '', summary_focus: '' }))}>
            <Plus className="w-4 h-4" /> Create Career Profile
          </Button>
          <div className="grid sm:grid-cols-2 gap-3">
            {careerProfiles.map((cp) => (
              <div key={cp.id} className="p-4 rounded-lg border border-slate-200 flex justify-between gap-2">
                <div>
                  <div className="text-sm font-semibold text-slate-900">{cp.name}</div>
                  <div className="text-xs text-blue-700">{cp.target_role}</div>
                  <div className="flex flex-wrap gap-1 mt-2">
                    {cp.priority_skills?.map((s) => <Badge key={s}>{s}</Badge>)}
                  </div>
                </div>
                <button onClick={() => deleteItem(`/api/profile/career-profiles/${cp.id}`)} className="text-slate-400 hover:text-rose-600 self-start">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}

function Field({
  label,
  value,
  onChange,
  placeholder,
}: {
  label: string;
  value: string;
  onChange: (val: string) => void;
  placeholder?: string;
}) {
  return (
    <div>
      <label className="block text-xs font-medium text-slate-700 mb-1">{label}</label>
      <input
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500/30"
      />
    </div>
  );
}


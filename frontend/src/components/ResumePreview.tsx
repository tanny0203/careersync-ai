import { ParsedResume } from '../types';

export function ResumePreview({
  data,
  fallbackTitle = 'Candidate Name',
}: {
  data: ParsedResume;
  fallbackTitle?: string;
}) {
  const contact = data?.contact || {};
  const contactParts = [
    contact.email,
    contact.phone,
    contact.location,
    contact.linkedin,
    contact.github,
    contact.portfolio,
  ].filter(Boolean);
  const order = data?.section_order || ['summary', 'skills', 'experience', 'projects', 'education', 'certifications'];

  return (
    <div className="bg-white border border-slate-200 rounded-lg p-6 sm:p-8 shadow-sm text-slate-800 max-w-[780px] mx-auto leading-relaxed">
      {/* Header */}
      <div className="text-center border-b border-slate-200 pb-4 mb-4">
        <h2 className="text-xl font-bold text-slate-900 tracking-tight">
          {contact.name || fallbackTitle}
        </h2>
        {contactParts.length > 0 && (
          <p className="text-xs text-slate-600 mt-1 break-words">{contactParts.join('  |  ')}</p>
        )}
      </div>

      <div className="space-y-4">
        {order.map((sec) => {
          if (sec === 'summary' && data?.summary) {
            return (
              <section key={sec}>
                <h3 className="text-xs font-bold uppercase tracking-wider text-blue-700 border-b border-slate-200 pb-1 mb-2">
                  Professional Summary
                </h3>
                <p className="text-xs text-slate-700">{data.summary}</p>
              </section>
            );
          }
          if (sec === 'skills' && data?.skills?.length) {
            return (
              <section key={sec}>
                <h3 className="text-xs font-bold uppercase tracking-wider text-blue-700 border-b border-slate-200 pb-1 mb-2">
                  Skills
                </h3>
                <p className="text-xs text-slate-700">{data.skills.join(', ')}</p>
              </section>
            );
          }
          if (sec === 'experience' && data?.experience?.length) {
            return (
              <section key={sec}>
                <h3 className="text-xs font-bold uppercase tracking-wider text-blue-700 border-b border-slate-200 pb-1 mb-2">
                  Experience
                </h3>
                <div className="space-y-3">
                  {data.experience.map((exp, i) => (
                    <div key={i}>
                      <div className="flex flex-wrap justify-between gap-2 text-xs">
                        <span className="font-semibold text-slate-900">
                          {[exp.role, exp.company].filter(Boolean).join(' — ')}
                        </span>
                        <span className="text-slate-500">{exp.date_range || exp.start_date}</span>
                      </div>
                      {exp.bullets?.length > 0 && (
                        <ul className="list-disc pl-4 mt-1 space-y-0.5 text-xs text-slate-700">
                          {exp.bullets.map((b, bi) => (
                            <li key={bi}>{b}</li>
                          ))}
                        </ul>
                      )}
                    </div>
                  ))}
                </div>
              </section>
            );
          }
          if (sec === 'projects' && data?.projects?.length) {
            return (
              <section key={sec}>
                <h3 className="text-xs font-bold uppercase tracking-wider text-blue-700 border-b border-slate-200 pb-1 mb-2">
                  Projects
                </h3>
                <div className="space-y-3">
                  {data.projects.map((p, i) => (
                    <div key={i}>
                      <div className="text-xs">
                        <span className="font-semibold text-slate-900">{p.title}</span>
                        {p.tech_stack?.length > 0 && (
                          <span className="text-slate-500 italic"> | {p.tech_stack.join(', ')}</span>
                        )}
                      </div>
                      {p.description && <p className="text-xs text-slate-700 mt-0.5">{p.description}</p>}
                      {p.bullets?.length > 0 && (
                        <ul className="list-disc pl-4 mt-1 space-y-0.5 text-xs text-slate-700">
                          {p.bullets.map((b, bi) => (
                            <li key={bi}>{b}</li>
                          ))}
                        </ul>
                      )}
                    </div>
                  ))}
                </div>
              </section>
            );
          }
          if (sec === 'education' && data?.education?.length) {
            return (
              <section key={sec}>
                <h3 className="text-xs font-bold uppercase tracking-wider text-blue-700 border-b border-slate-200 pb-1 mb-2">
                  Education
                </h3>
                <div className="space-y-1.5">
                  {data.education.map((edu, i) => (
                    <div key={i} className="text-xs">
                      <span className="font-semibold text-slate-900">{edu.degree}</span>
                      <span className="text-slate-600">
                        {[edu.institution, edu.year || edu.end_year, edu.grade ? `Grade: ${edu.grade}` : '']
                          .filter(Boolean)
                          .map((x) => ` | ${x}`)
                          .join('')}
                      </span>
                    </div>
                  ))}
                </div>
              </section>
            );
          }
          if (sec === 'certifications' && data?.certifications?.length) {
            return (
              <section key={sec}>
                <h3 className="text-xs font-bold uppercase tracking-wider text-blue-700 border-b border-slate-200 pb-1 mb-2">
                  Certifications
                </h3>
                <ul className="list-disc pl-4 space-y-0.5 text-xs text-slate-700">
                  {data.certifications.map((c, i) => (
                    <li key={i}>
                      {typeof c === 'string'
                        ? c
                        : [c.name, c.issuer, c.issue_date].filter(Boolean).join(' — ')}
                    </li>
                  ))}
                </ul>
              </section>
            );
          }
          return null;
        })}
        {data?.achievements && data.achievements.length > 0 && (
          <section>
            <h3 className="text-xs font-bold uppercase tracking-wider text-blue-700 border-b border-slate-200 pb-1 mb-2">
              Achievements
            </h3>
            <ul className="list-disc pl-4 space-y-0.5 text-xs text-slate-700">
              {data.achievements.map((a, i) => (
                <li key={i}>{a}</li>
              ))}
            </ul>
          </section>
        )}
      </div>
    </div>
  );
}


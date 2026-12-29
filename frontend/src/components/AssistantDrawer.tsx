import { useEffect, useState } from 'react';
import { MessageSquare, Send, ShieldCheck, X } from 'lucide-react';
import { apiRequest } from '../api';
import { Button } from './ui';

interface Msg {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  meta?: { source?: string; used_resume?: boolean; used_jd?: boolean };
}

const QUICK_PROMPTS = [
  'Why is my resume score low?',
  'Which projects are most relevant?',
  'What should I prepare before this interview?',
  'What skills should I prove vs add?',
];

export function AssistantDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);

  useEffect(() => {
    if (!open) return;
    apiRequest<Msg[]>('/api/assistant/history')
      .then(setMessages)
      .catch(() => {});
  }, [open]);

  if (!open) return null;

  const send = async (text?: string) => {
    const msg = (text ?? input).trim();
    if (!msg || sending) return;
    setSending(true);
    setInput('');
    const tempUser: Msg = { id: Date.now(), role: 'user', content: msg };
    setMessages((prev) => [...prev, tempUser]);
    try {
      const reply = await apiRequest<Msg>('/api/assistant/chat', {
        method: 'POST',
        body: JSON.stringify({ message: msg }),
      });
      setMessages((prev) => [...prev, reply]);
    } catch {
      setMessages((prev) => [
        ...prev,
        { id: Date.now() + 1, role: 'assistant', content: 'Sorry, could not reach the assistant right now. Please try again.' },
      ]);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/30">
      <div className="bg-white w-full max-w-md h-full shadow-2xl border-l border-slate-200 flex flex-col">
        <div className="flex items-center justify-between px-4 py-3 border-b border-slate-200">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-blue-700 text-white flex items-center justify-center">
              <MessageSquare className="w-4 h-4" />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-slate-900">Career Assistant</h3>
              <p className="text-[11px] text-slate-500 flex items-center gap-1">
                <ShieldCheck className="w-3 h-3 text-emerald-600" />
                Grounded in your resume & matched JD
              </p>
            </div>
          </div>
          <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-3">
          {messages.length === 0 && (
            <div className="space-y-3">
              <p className="text-xs text-slate-600 leading-relaxed">
                Ask anything about your uploaded resume, score breakdown, project priorities, or interview prep.
              </p>
              <div className="flex flex-col gap-2">
                {QUICK_PROMPTS.map((p) => (
                  <button
                    key={p}
                    onClick={() => send(p)}
                    className="text-left text-xs px-3 py-2 rounded-lg border border-slate-200 hover:border-blue-300 hover:bg-blue-50/50 text-slate-700 transition-colors"
                  >
                    {p}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((m) => (
            <div key={m.id} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div
                className={`max-w-[85%] rounded-xl px-3.5 py-2.5 text-xs leading-relaxed whitespace-pre-line ${
                  m.role === 'user'
                    ? 'bg-blue-700 text-white'
                    : 'bg-slate-100 text-slate-800 border border-slate-200/70'
                }`}
              >
                {m.content.replace(/\*\*/g, '')}
                {m.role === 'assistant' && m.meta?.source && (
                  <div className="mt-1.5 text-[10px] text-slate-500">
                    Source: {m.meta.source === 'rule_based_fallback' ? 'Grounded rule engine (no LLM key set)' : m.meta.source}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            send();
          }}
          className="p-3 border-t border-slate-200 flex gap-2"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about your resume or JD..."
            className="flex-1 text-sm px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500/30"
          />
          <Button type="submit" size="sm" loading={sending} aria-label="Send">
            <Send className="w-4 h-4" />
          </Button>
        </form>
      </div>
    </div>
  );
}


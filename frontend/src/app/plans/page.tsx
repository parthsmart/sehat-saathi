"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { CalendarDays, ClipboardList, Plus, Scale, Trash2 } from "lucide-react";
import { api, inr } from "@/lib/api";
import { useT, type TKey } from "@/lib/i18n";
import { BudgetBar, budgetStatus, ConfirmDialog, EmptyState, ErrorState, Skeleton, StatusBadge } from "@/components/ui";

type Item = { id: number; title: string; kind: string; scheduled_on: string | null; estimated_cost: number; actual_cost: number | null; done: boolean };
type Plan = { id: number; title: string; budget: number; items: Item[]; totals: { estimated: number; expected: number; spent: number; over_budget: boolean } };
const KINDS = ["consultation", "test", "procedure", "medicine", "other"];
const emptyItem = { title: "", kind: "consultation", scheduled_on: "", estimated_cost: 0 };

export default function Plans() {
  const { t, lang } = useT();
  const [plans, setPlans] = useState<Plan[] | null>(null);
  const [err, setErr] = useState(false);
  const [title, setTitle] = useState("");
  const [budget, setBudget] = useState(50000);
  const [drafts, setDrafts] = useState<Record<number, typeof emptyItem>>({});
  const [toDelete, setToDelete] = useState<Plan | null>(null);

  const load = () => api<Plan[]>("/api/plans").then((p) => { setPlans(p); setErr(false); }).catch(() => setErr(true));
  useEffect(() => { load(); }, []);

  async function createPlan(e: React.FormEvent) {
    e.preventDefault();
    if (!title.trim()) return;
    try { await api("/api/plans", { body: { title, budget } }); setTitle(""); load(); } catch { setErr(true); }
  }
  async function addItem(planId: number) {
    const item = drafts[planId] ?? emptyItem;
    if (!item.title.trim()) return;
    try {
      await api(`/api/plans/${planId}/items`, { body: { ...item, scheduled_on: item.scheduled_on || null } });
      setDrafts((d) => ({ ...d, [planId]: emptyItem })); load();
    } catch { setErr(true); }
  }
  async function setPaid(planId: number, it: Item, value: string) {
    const actual_cost = value.trim() === "" ? it.estimated_cost : Math.max(0, Math.round(Number(value)));
    if (!Number.isFinite(actual_cost) || actual_cost === it.actual_cost) return;
    try { await api(`/api/plans/${planId}/items/${it.id}`, { method: "PATCH", body: { ...it, actual_cost } }); load(); } catch { setErr(true); }
  }
  async function toggle(planId: number, it: Item) {
    try {
      await api(`/api/plans/${planId}/items/${it.id}`, { method: "PATCH", body: { ...it, done: !it.done, actual_cost: !it.done ? it.actual_cost ?? it.estimated_cost : it.actual_cost } });
      load();
    } catch { setErr(true); }
  }
  async function confirmDelete() {
    if (!toDelete) return;
    const id = toDelete.id;
    setToDelete(null);
    try { await api(`/api/plans/${id}`, { method: "DELETE" }); load(); } catch { setErr(true); }
  }
  const today = new Date().toISOString().slice(0, 10);
  const fmtDate = (d: string) => new Date(d + "T00:00:00").toLocaleDateString(lang === "hi" ? "hi-IN" : "en-IN", { day: "numeric", month: "short" });

  return (
    <div className="space-y-6">
      <header>
        <h1 className="page-title">{t("p.title")}</h1>
        <p className="page-sub mt-1.5">{t("p.sub")}</p>
      </header>

      <form onSubmit={createPlan} className="card grid gap-3 sm:grid-cols-[minmax(0,1fr)_160px_auto] sm:items-end">
        <div>
          <label className="label" htmlFor="p-new">{t("p.new")}</label>
          <input id="p-new" className="input mt-1.5" placeholder={t("p.newPh")} value={title} onChange={(e) => setTitle(e.target.value)} />
        </div>
        <div>
          <label className="label" htmlFor="p-budget">{t("p.budget")}</label>
          <input id="p-budget" type="number" inputMode="numeric" min={0} className="input num mt-1.5" value={budget} onChange={(e) => setBudget(+e.target.value)} />
        </div>
        <button className="btn" disabled={!title.trim()}><Plus size={17} aria-hidden />{t("p.create")}</button>
      </form>

      {err && <ErrorState onRetry={load} />}
      {plans === null && !err && <div className="card space-y-3"><Skeleton className="h-5 w-1/3" /><Skeleton className="h-3 w-full" /><Skeleton className="h-10 w-full" /></div>}
      {plans?.length === 0 && (
        <div className="card">
          <EmptyState icon={ClipboardList} title={t("p.emptyTitle")} body={t("p.emptyBody")}
            action={<Link href="/compare" className="btn-ghost"><Scale size={16} aria-hidden />{t("nav.compare")}</Link>} />
        </div>
      )}

      {plans?.map((p) => {
        const { status, remaining } = budgetStatus(p.totals.expected, p.budget);
        const draft = drafts[p.id] ?? emptyItem;
        const setDraft = (patch: Partial<typeof emptyItem>) => setDrafts((d) => ({ ...d, [p.id]: { ...draft, ...patch } }));
        return (
          <section key={p.id} className="card" aria-labelledby={`plan-${p.id}`}>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="min-w-0">
                <h2 id={`plan-${p.id}`} className="text-[19px] font-semibold">{p.title}</h2>
                <div className="mt-1.5"><StatusBadge status={status} /></div>
              </div>
              <button className="btn-quiet text-bad hover:bg-bad-bg" onClick={() => setToDelete(p)}><Trash2 size={16} aria-hidden />{t("p.delete")}</button>
            </div>

            <dl className="mt-4 grid grid-cols-2 gap-3 text-[14px] sm:grid-cols-4">
              <div><dt className="text-sub">{t("p.totalBudget")}</dt><dd className="num text-[17px] font-semibold text-ink">{inr(p.budget)}</dd></div>
              <div><dt className="text-sub">{t("p.estimated")}</dt><dd className="num text-[17px] font-semibold text-ink">{inr(p.totals.estimated)}</dd></div>
              <div><dt className="text-sub">{t("p.spent")}</dt><dd className="num text-[17px] font-semibold text-ink">{inr(p.totals.spent)}</dd></div>
              <div><dt className="text-sub">{t("p.left")}</dt><dd className={`num text-[17px] font-semibold ${remaining < 0 ? "text-bad" : "text-ink"}`}>{inr(remaining)}</dd></div>
            </dl>
            <div className="mt-3"><BudgetBar total={p.totals.expected} budget={p.budget} /></div>
            {p.totals.over_budget && <p className="mt-2 text-[13.5px] font-medium text-bad">{t("p.overBudget")}</p>}

            {p.items.length > 0 && (
              <ul className="mt-4 divide-y divide-line border-t border-line">
                {p.items.map((it) => {
                  const overdue = !it.done && it.scheduled_on && it.scheduled_on < today;
                  return (
                    <li key={it.id} className="flex flex-wrap items-center gap-x-3 gap-y-1 py-2.5">
                      <label className="flex min-h-11 w-full min-w-0 items-center gap-3 sm:w-auto sm:flex-1">
                        <input type="checkbox" checked={it.done} onChange={() => toggle(p.id, it)} aria-label={`${t("p.markDone")}: ${it.title}`} />
                        <span className={`min-w-0 flex-1 text-[14.5px] sm:flex-initial ${it.done ? "text-muted line-through" : "text-ink"}`}>{it.title}</span>
                        <span className="chip-gray shrink-0">{KINDS.includes(it.kind) ? t(`p.kind.${it.kind}` as TKey) : it.kind}</span>
                      </label>
                      <span className={`flex items-center gap-1 text-[13px] ${overdue ? "font-medium text-bad" : "text-sub"}`}>
                        <CalendarDays size={14} aria-hidden />{it.scheduled_on ? fmtDate(it.scheduled_on) : t("p.noDate")}{overdue && ` · ${t("p.overdue")}`}
                      </span>
                      {it.done ? (
                        <span className="flex items-center gap-2 text-[13px] text-sub">
                          <span>{t("p.paid")} ₹</span>
                          <input key={it.actual_cost} type="number" inputMode="numeric" min={0} defaultValue={it.actual_cost ?? it.estimated_cost} aria-label={t("p.paidFor", { t: it.title })}
                            className="input num min-h-10 w-28 text-right" onBlur={(e) => setPaid(p.id, it, e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") e.currentTarget.blur(); }} />
                          <span className="num">{t("p.vsEst", { x: inr(it.estimated_cost) })}</span>
                        </span>
                      ) : <span className="num ml-auto w-24 text-right text-[14.5px] font-medium text-ink">{inr(it.estimated_cost)}</span>}
                    </li>
                  );
                })}
              </ul>
            )}

            <form className="mt-4 grid gap-2 border-t border-line pt-4 sm:grid-cols-[minmax(0,1fr)_140px_150px_110px_auto]" onSubmit={(e) => { e.preventDefault(); addItem(p.id); }}>
              <label className="sr-only" htmlFor={`st-${p.id}`}>{t("p.addStep")}</label>
              <input id={`st-${p.id}`} className="input" placeholder={t("p.stepPh")} value={draft.title} onChange={(e) => setDraft({ title: e.target.value })} />
              <label className="sr-only" htmlFor={`sk-${p.id}`}>{t("p.kind")}</label>
              <select id={`sk-${p.id}`} className="input" value={draft.kind} onChange={(e) => setDraft({ kind: e.target.value })}>
                {KINDS.map((k) => <option key={k} value={k}>{t(`p.kind.${k}` as TKey)}</option>)}
              </select>
              <label className="sr-only" htmlFor={`sd-${p.id}`}>{t("p.date")}</label>
              <input id={`sd-${p.id}`} type="date" className="input" value={draft.scheduled_on} onChange={(e) => setDraft({ scheduled_on: e.target.value })} />
              <label className="sr-only" htmlFor={`sc-${p.id}`}>{t("p.cost")}</label>
              <input id={`sc-${p.id}`} type="number" inputMode="numeric" min={0} className="input num" placeholder="₹" value={draft.estimated_cost || ""} onChange={(e) => setDraft({ estimated_cost: +e.target.value })} />
              <button className="btn-ghost" disabled={!draft.title.trim()}><Plus size={16} aria-hidden />{t("p.add")}</button>
            </form>
          </section>
        );
      })}

      <ConfirmDialog open={!!toDelete} title={t("p.delete")} body={t("p.deleteQ", { t: toDelete?.title ?? "" })}
        confirmLabel={t("p.confirmDelete")} cancelLabel={t("p.cancel")} onConfirm={confirmDelete} onCancel={() => setToDelete(null)} />
    </div>
  );
}

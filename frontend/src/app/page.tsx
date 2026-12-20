"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

const FEATURES = [
  { href: "/assistant", title: "Ask the assistant", hi: "सहायक से पूछें", body: "Describe symptoms in English or Hindi and find out which specialist to see." },
  { href: "/estimate", title: "Estimate treatment cost", hi: "खर्च का अनुमान", body: "An itemised cost range with a confidence level and likely extra costs." },
  { href: "/discover", title: "Find hospitals near you", hi: "नज़दीकी अस्पताल", body: "Filter by specialty, distance, price, PM-JAY and 24×7 emergency." },
  { href: "/compare", title: "Compare and decide", hi: "तुलना करें", body: "Ranks hospitals by your priorities and explains each recommendation." },
  { href: "/plans", title: "Plan and track", hi: "योजना बनाएं", body: "Budgets, appointments, reminders and a health profile you control." },
  { href: "/reports", title: "Understand a report", hi: "रिपोर्ट समझें", body: "Paste a lab report and get a plain-language summary." },
];

type Reminder = { item_id: number; title: string; scheduled_on: string; overdue: boolean; days_left: number };

export default function Home() {
  const [reminders, setReminders] = useState<Reminder[]>([]);
  const [online, setOnline] = useState<boolean | null>(null);
  useEffect(() => {
    api("/api/health").then(() => setOnline(true)).catch(() => setOnline(false));
    api<Reminder[]>("/api/reminders").then(setReminders).catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <section className="card bg-gradient-to-br from-brand-600 to-brand-700 text-white">
        <p className="text-sm opacity-80">स्वास्थ्य साथी · Your healthcare companion</p>
        <h1 className="mt-1 text-3xl font-semibold">Find the right care at a price you can plan for.</h1>
        <p className="mt-2 max-w-2xl text-sm opacity-90">
          Find out which specialist to see, compare nearby hospitals, and estimate the full cost of treatment before you go.
        </p>
        <div className="mt-4 flex flex-wrap gap-2">
          <Link href="/assistant" className="rounded-xl bg-white px-4 py-2 text-sm font-medium text-brand-700">Start with the assistant</Link>
          <Link href="/estimate" className="rounded-xl border border-white/40 px-4 py-2 text-sm font-medium">Estimate a cost</Link>
        </div>
      </section>

      {online === false && (
        <div className="notice">Backend not reachable at the configured API URL. Start it with <code>uvicorn app.main:app</code>.</div>
      )}

      {reminders.length > 0 && (
        <section className="card">
          <h2 className="font-semibold">Upcoming this week</h2>
          <ul className="mt-2 divide-y divide-black/5 text-sm">
            {reminders.map((r) => (
              <li key={r.item_id} className="flex justify-between py-2">
                <span>{r.title}</span>
                <span className={r.overdue ? "text-red-600" : "text-black/50"}>
                  {r.overdue ? "Overdue" : r.days_left === 0 ? "Today" : `in ${r.days_left} day(s)`}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {FEATURES.map((f) => (
          <Link key={f.href} href={f.href} className="card transition hover:-translate-y-0.5 hover:shadow-md">
            <p className="text-xs text-brand-700">{f.hi}</p>
            <h3 className="mt-1 font-semibold">{f.title}</h3>
            <p className="mt-1 text-sm text-black/60">{f.body}</p>
          </Link>
        ))}
      </section>
    </div>
  );
}

"use client";
import dynamic from "next/dynamic";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { Component, useCallback, useEffect, useRef, useState, useSyncExternalStore, type ReactNode } from "react";
import BrandMark from "@/components/BrandMark";
import { LangSwitch } from "@/components/ui";
import { track } from "@/lib/analytics";
import { api } from "@/lib/api";
import { useT } from "@/lib/i18n";
import { COPY, FACTS, GITHUB_URL, NHA_URL } from "./copy";
import "./landing.css";

const Scene = dynamic(() => import("./Scene"), { ssr: false });
const CHAPTERS = ["hero", "problem", "ask", "check", "cost", "quote", "find", "end"] as const;

/** If the 3D scene throws, the still picture behind it stays and the page keeps working. */
class SceneBoundary extends Component<{ children: ReactNode; onError: () => void }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  componentDidCatch() { this.props.onError(); }
  render() { return this.state.failed ? null : this.props.children; }
}

let gl2: boolean | null = null;
function hasWebGL2() {
  if (gl2 === null) {
    try {
      const gl = document.createElement("canvas").getContext("webgl2");
      gl2 = !!gl;
      gl?.getExtension("WEBGL_lose_context")?.loseContext();
    } catch { gl2 = false; }
  }
  return gl2;
}
const MOTION = "(prefers-reduced-motion: reduce)";
const never = () => () => {};
const onMotion = (cb: () => void) => { const m = matchMedia(MOTION); m.addEventListener("change", cb); return () => m.removeEventListener("change", cb); };

export default function Landing() {
  const { lang } = useT();
  const c = COPY[lang];
  const [counts, setCounts] = useState({ cities: FACTS.cities, facilities: FACTS.facilities });
  useEffect(() => {
    api<{ counts: typeof counts }>("/api/model-card")
      .then(({ counts: n }) => { if (n?.facilities > 0 && n.cities > 0) setCounts(n); })
      .catch(() => {}); // keep the last checked counts
  }, []);
  const findNote = c.find.note.replace("{facilities}", counts.facilities.toLocaleString("en-IN")).replace("{cities}", String(counts.cities));
  const can3d = useSyncExternalStore(never, hasWebGL2, () => false);
  const still = useSyncExternalStore(onMotion, () => matchMedia(MOTION).matches, () => false);
  const lite = useSyncExternalStore(never, () => (navigator.hardwareConcurrency ?? 8) <= 4, () => false);
  const [ready, setReady] = useState(false);
  const [lost, setLost] = useState(false);
  const chapter = useRef(0);
  const wake = useRef<(() => void) | null>(null);
  const main = useRef<HTMLElement>(null);
  const onReady = useCallback(() => setReady(true), []);
  const onLost = useCallback(() => { setLost(true); setReady(false); }, []);

  useEffect(() => {
    track("landing_viewed");
    const seen = new Set<number>([0]);
    // Each chapter holds still for a moment, then the camera travels while the next text arrives.
    const read = () => {
      const s = main.current?.querySelectorAll<HTMLElement>("section");
      if (!s?.length) return;
      const vh = window.innerHeight;
      let n = 0;
      s.forEach((el, i) => {
        const r = el.getBoundingClientRect();
        if (r.top <= 1) n = i + (i < s.length - 1 ? Math.min(1, Math.max(0, 1 - (r.bottom - 0) / vh)) : 0);
      });
      chapter.current = n;
      wake.current?.();
      const k = Math.round(n);
      if (!seen.has(k)) { seen.add(k); track("landing_chapter_reached", { chapter: CHAPTERS[k] }); }
    };
    read();
    window.addEventListener("scroll", read, { passive: true });
    window.addEventListener("resize", read);
    return () => { window.removeEventListener("scroll", read); window.removeEventListener("resize", read); };
  }, [lang]);

  const app = (cta: string, cls = "btn") => (
    <Link href="/home" className={`${cls} lp-cta`} onClick={() => track("landing_cta_clicked", { cta })}>{c.open}<ArrowRight size={18} aria-hidden /></Link>
  );

  return (
    <div className="lp">
      <a href="/home" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-xl focus:bg-white focus:px-4 focus:py-3">{c.skip}</a>
      <div className="lp-stage" role="img" aria-label={c.alt}>
        <div className="lp-poster" data-off={ready || undefined} />
        {can3d && !lost && (
          <SceneBoundary onError={onLost}>
            <div className="lp-canvas" data-on={ready || undefined}>
              <Scene chapter={chapter} wake={wake} world={c.world} still={still} lite={lite} onReady={onReady} onLost={onLost} />
            </div>
          </SceneBoundary>
        )}
      </div>

      <header className="lp-head">
        <Link href="/" className="flex items-center gap-2.5 rounded-lg" aria-label="Sehat Saathi">
          <BrandMark size={34} />
          <span className="lp-name">{lang === "hi" ? "सेहत साथी" : "Sehat Saathi"}</span>
        </Link>
        <div className="flex items-center gap-2 sm:gap-3">
          <LangSwitch compact />
          <span className="hidden sm:inline-flex">{app("header")}</span>
        </div>
      </header>

      <main ref={main}>
        <section className="lp-sec">
          <div className="lp-text"><div className="lp-in">
            <h1>{c.hero.h}</h1>
            <p>{c.hero.p}</p>
            <div className="lp-actions">
              {app("hero")}
              <a href="#story" className="btn-ghost">{c.follow}</a>
            </div>
          </div></div>
        </section>
        <section className="lp-sec" id="story">
          <div className="lp-text"><div className="lp-in">
            <h2>{c.problem.h}</h2>
            <p>{c.problem.p}</p>
            <p className="lp-note">{c.problem.fact} <a href={NHA_URL} target="_blank" rel="noopener noreferrer">{c.problem.src}</a></p>
          </div></div>
        </section>
        <section className="lp-sec">
          <div className="lp-text"><div className="lp-in"><h2>{c.ask.h}</h2><p>{c.ask.p}</p></div></div>
        </section>
        <section className="lp-sec">
          <div className="lp-text"><div className="lp-in"><h2>{c.check.h}</h2><p>{c.check.p}</p></div></div>
        </section>
        <section className="lp-sec">
          <div className="lp-text"><div className="lp-in">
            <h2>{c.cost.h}</h2>
            <p>{c.cost.p}</p>
            <p className="lp-note">{c.cost.note} <Link href="/about-estimates">{c.cost.link}</Link></p>
          </div></div>
        </section>
        <section className="lp-sec">
          <div className="lp-text"><div className="lp-in">
            <h2>{c.quote.h}</h2>
            <p>{c.quote.p}</p>
            <p className="lp-note"><Link href="/quote" onClick={() => track("landing_cta_clicked", { cta: "quote" })}>{c.quote.link}</Link></p>
          </div></div>
        </section>
        <section className="lp-sec">
          <div className="lp-text"><div className="lp-in"><h2>{c.find.h}</h2><p>{c.find.p}</p><p className="lp-note">{findNote}</p></div></div>
        </section>
        <section className="lp-sec lp-last">
          <div className="lp-text"><div className="lp-in">
            <h2>{c.end.h}</h2>
            <p>{c.end.p}</p>
            <div className="lp-actions">
              {app("end")}
              <a href={GITHUB_URL} target="_blank" rel="noopener noreferrer" className="btn-ghost" onClick={() => track("landing_cta_clicked", { cta: "github" })}>{c.end.code}</a>
            </div>
            <p className="lp-note">{c.end.foot} © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap contributors</a></p>
          </div></div>
        </section>
      </main>
    </div>
  );
}

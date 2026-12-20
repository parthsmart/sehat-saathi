# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

(Responsive web app; the Android APK is the same web app wrapped with Capacitor, so it stays `web`.)

## Users
Two primary groups, weighted equally:
- **Patients and family caregivers** in Tier 2 and Tier 3 Indian cities, usually on a budget Android phone with patchy data, trying to work out where to go for care and what it will cost before committing money.
- **Helpers acting for patients**, such as ASHA workers, pharmacists and clinic staff, who use the app repeatedly through the day and need speed over hand-holding.

A secondary group is **healthcare administrators**, who maintain facility data (ratings, 24×7 emergency, PM-JAY, NABH) and retrain the cost model.

## Product Purpose
Take the guesswork out of seeking care: which specialist to see, which nearby facility, and how much it will really cost, including the extras people don't plan for. Success means a family can walk into a hospital knowing a realistic budget range and why that hospital was a sensible choice.

## Positioning
It combines specialty routing, an ML cost range with stated confidence, and an explainable hospital ranking in one flow, tuned for smaller cities rather than metros, with Hindi support and PM-JAY awareness.

## Operating Context
- Hackathon prototype, judged on innovation, technical depth, AI/ML, UI/UX and feasibility, and presented live on web and as an Android APK.
- Typical use happens in a hurry: a family member on a phone in a hospital corridor or at home the night before.

## Capabilities and Constraints
- **Modules:** AI assistant (EN/HI, specialty suggestions, red-flag emergency detection), cost estimator (P10/P50/P90 ranges, confidence, itemised breakdown, add-on costs, data source), discovery map (OSM/Leaflet, filters), comparison with weighted explainable ranking, plans/budgets/reminders, a consent-gated health profile, report summarisation, and an admin console.
- **Stack:** Next.js 15 (App Router, Tailwind v4) frontend and FastAPI + SQLite + scikit-learn backend, with Claude as the LLM and rule-based fallbacks.
- **Hard rules:** every cost must be labelled indicative; the assistant never diagnoses; data is synthetic only; the profile requires explicit consent and can be deleted.
- **Open decision:** the final product name. The team has its own name, still to come, and "Sehat Saathi" is a working name.

## Brand Commitments
- Working name "Sehat Saathi" (स्वास्थ्य/सेहत साथी, "health companion"). No logo yet.
- Language: opens in English with an always-visible Hindi toggle.
- Voice: plain, calm, reassuring; never alarmist and never clinical jargon without explanation.

## Evidence on Hand
- A synthetic dataset: 20 cities, 248 facilities, about 1.8k doctors, 34 procedures, 4.8k price points.
- Cost-model holdout metrics: about 10.6% median error and about 78% P10–P90 coverage.
- No real testimonials, partner hospitals, or usage numbers exist; do not fabricate any.

## Product Principles
1. **Money clarity over precision theatre:** show honest ranges and confidence, never a single falsely exact number.
2. **Safety first:** emergency signs override everything, with 108/112 always one tap away.
3. **Explain every recommendation:** no black-box ranking.
4. **Works on a cheap phone in a hurry:** a thumb-reachable, low-data UI that is legible in sunlight.
5. **The user owns their data:** consent before storage, and deletion in one tap.

## Accessibility & Inclusion
- WCAG 2.2 AA contrast and tap targets of at least 44px.
- Devanagari must render well, so the font needs Hindi glyph support.
- Low-literacy friendly: icons paired with words, short labels, numbers in Indian format (₹1,23,456).
- Must work at 360px width and in the Android WebView.

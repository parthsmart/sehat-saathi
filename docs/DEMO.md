# Demo script: 5 minutes

**Story:** Ramesh's father (68) in **Gorakhpur** has blurry vision. A local hospital has handed them a cataract quotation for ₹18,000. Follow one family from "what's wrong?" to "what will it really cost?" and "can we trust this quote?".

Speak to the problem, not the tech. Each step shows one feature in under a minute.

## Before you start (10 minutes earlier)

- [ ] Backend running from the latest `main`: `cd backend; .venv\Scripts\uvicorn app.main:app --port 8000`
- [ ] Frontend running: `cd frontend; npm run dev`, then open http://localhost:3000 and leave it on the home page.
- [ ] Open the **Admin** page and check AI status. At least Gemini and Groq should show `ok`. If they don't, the demo still works on rules; just don't claim "checked by two AIs".
- [ ] Have the printed **sample quotation photo** on your phone (or `backend/tests/sample_report.pdf` for reports).
- [ ] Android phone or emulator with the APK installed, on the same Wi-Fi, with the backend on `--host 0.0.0.0`. Trusted network only.
- [ ] Browser zoom at 110–125% so the back row can read it. Close other tabs and silence notifications.

---

## 0:00 – The problem (30 s, slide 2)

> "In Tier 2 and Tier 3 India, most health spending is out of pocket. Families don't know which specialist to see, which hospital is fair, or what the final bill will be. A quotation says ₹18,000, and the bill comes to ₹25,000. Sehat Saathi fixes that, in Hindi or English."

## 0:30 – AI assistant: "what's wrong, who do we see?" (50 s) → `/assistant`

1. Type in Hinglish: **`Mere papa ko 2 hafte se aankh se dhundhla dikh raha hai, Gorakhpur`**
2. Point at: urgency **routine**, specialist **Ophthalmology**, follow-up questions, and the "not a diagnosis" line.
3. Then type **`seene mein dard ho raha hai`** (chest pain): the red emergency banner with 108 appears instantly.

> "Emergency detection is plain rules, so it never waits on an AI. For everything else, two free AI models answer separately and must agree. Our rules engine is the third vote."

## 1:20 – Cost estimate: "what should it cost?" (40 s) → `/estimate`

1. Cataract surgery, Gorakhpur (Tier 3), private hospital, age **60+**.
2. Point at the range: **₹19,800 – ₹24,000 – ₹28,300**, with **high confidence (2,368 similar cases)**, the itemised breakdown and likely extra costs. Scroll to the green card: the **official PM-JAY package rate** (₹4,500 + ₹3,000 lens, HBP 2022), free for eligible families.

> "So the ₹18,000 quote already looks low for his age. That's our first hint something is left out. This is our own machine-learning model, not a chatbot guess. Its median error is 11.2%, against 24% for a simple average. And here, the official government PM-JAY rate for the same surgery: ₹4,500 plus ₹3,000 for the lens."

## 2:00 – Find care + doctors (40 s) → `/discover`

1. City Gorakhpur, specialty Ophthalmology. Show the map and list.
2. Switch to **Doctors**: set fee **up to ₹500** and day **Saturday**.
3. Point at the week strip and "Call to book". Tick **PM-JAY**: government options are nearly free.

## 2:40 – Quotation checker, the "wow" moment (70 s) → `/quote`

1. Tap **Scan photo or PDF** and take a photo of the printed quotation (or click **Use a sample quotation**).
2. The text appears for checking, with names removed automatically. Click **Check for hidden costs**.
3. Point at:
   - **Quoted ₹18,000 → likely ₹25,040**, about 39% more.
   - **Warning signs, "Be careful with this quotation":** 4 items with no fixed price, complications billed with no limit. Each quotes the exact line.
   - **Questions to ask the hospital:** switch to Hindi and copy them all to WhatsApp.

> "The AI only reads the paper. Every rupee comes from our model, and every warning points to the line it came from."

## 3:50 – Compare and plan (40 s) → `/journey` or `/compare`

1. In Journey, compare 3 hospitals for cataract: the cheapest package isn't the cheapest **journey** once you add travel, tests and follow-ups.
2. **Save to My Plans** to track spending and get reminders.

## 4:30 – Android + close (30 s, slides 8–9)

1. Show the same app on the phone (Capacitor, one codebase).
2. Close:

> "Sehat Saathi uses free AI, cross-checked, with our own cost model and safety rules underneath. It works offline on rules, speaks Hindi, and runs on the phones our users already have. Thank you."

---

## If something breaks

| Problem | Do this |
|---|---|
| AI keys hit their rate limit or the Wi-Fi drops | Keep going. Everything falls back to rules, and the result screens look the same. |
| Photo scan fails | Click **Use a sample quotation**. Same result. |
| Phone can't reach the backend | Show the web app in the browser's mobile view (F12 → device toolbar). |
| Backend won't start | Delete `backend/healthnav.db` and `backend/artifacts/`, then restart. It reseeds and retrains in about 30 seconds. |

## Likely judge questions

- **"Is the data real?"** The hospitals are: 827 real facilities from OpenStreetMap (names, locations, phones where mapped), and the PM-JAY package rates are the official HBP 2022 figures. Hospitals don't publish their own package prices or doctor rosters, so those are model estimates and sample profiles, and the app labels them on every screen.
- **"Why trust a free AI with health?"** It never diagnoses or sets prices. Two models must agree, quotes must exist in the source, emergencies use rules, and identifiers are scrubbed before anything leaves the server.
- **"How accurate is the cost model?"** On held-out data: 11.2% median error, ₹4,484 mean absolute error, and 79% of bills inside the predicted range. See the Admin page.
- **"What does it cost to run?"** ₹0 in AI fees on free tiers. With no keys it still runs on rules.
- **"What's next?"** Real rate data from hospitals and insurers, proper login, generic-medicine price comparison, and a WhatsApp interface.

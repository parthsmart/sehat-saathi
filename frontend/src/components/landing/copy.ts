// Example figures come from our own API for one case: cataract surgery, Gorakhpur, private hospital, age 60+.
// Quote total: sample quotation, private hospital, tier 3 pricing.
// Checked on 2026-12-21. Re-run /api/estimate and /api/quote/sample + /analyze if the price model is retrained.
export const FACTS = {
  quoted: 18000, lens: 3500, medicines: 2400, tests: 290,
  low: 19700, typical: 24700, high: 29100,
  modelError: "11.3%", listError: "18.8%",
  cities: 104, facilities: 8417, // shown until the server sends its current counts
};
export const LIKELY = FACTS.quoted + FACTS.lens + FACTS.medicines + FACTS.tests;
export const NHA_URL = "https://www.pib.gov.in/PressReleaseIframePage.aspx?PRID=2241080&lang=2&reg=48";
export const GITHUB_URL = "https://github.com/parthsmart/sehat-saathi";

export const COPY = {
  en: {
    open: "Open the app",
    follow: "Follow one family's trip",
    skip: "Skip to the app",
    hero: { h: "Know the right care and the likely cost, before you go.", p: "Sehat Saathi helps families in India's smaller cities pick the right doctor, check a hospital's quote and plan the trip, in Hindi or English." },
    problem: { h: "The quote says ₹18,000. It doesn't say what's missing.", p: "Papa needs cataract surgery in Gorakhpur. Which doctor should he see? Is the price fair? What else will be billed later?", fact: "In 2021–22, people in India paid 39.4% of all health spending from their own pockets.", src: "National Health Accounts" },
    ask: { h: "Say it the way you'd say it at home.", p: "Type or speak in Hindi, English or a mix of both. Saathi suggests which specialist to see. It never diagnoses, and it sends emergencies to 108." },
    check: { h: "No single AI gets the last word.", p: "Safety rules look for emergencies first. Then two AI models cross-check your words, and a third one settles it if they disagree. AI never sets a price." },
    cost: { h: "Know the likely price before anyone quotes one.", p: "For Papa's surgery in a private hospital we estimate ₹19,700 to ₹29,100. You can see what pushes the price up or down.", note: "Trained on simulated bills built around public rate lists, not real hospital bills. On test bills it was off by 11.3%, against 18.8% for a plain price list.", link: "How we make these estimates" },
    quote: { h: "Find what the quote left out.", p: "The lens, medicines and tests were going to be billed separately. With them, ₹18,000 becomes about ₹24,190. Saathi also writes the questions to ask the hospital.", link: "Check a quotation" },
    find: { h: "Compare the whole trip, not just the operation.", p: "Saathi adds travel, stay and follow-up visits to each hospital's price, so you can see which one really costs less.", note: "{facilities} real hospitals and clinics across {cities} cities, from OpenStreetMap. The town here is illustrated; the hospital names are real." },
    end: { h: "Start with what's worrying you.", p: "Free to use. No sign-up needed.", code: "See the code on GitHub", foot: "Sehat Saathi gives information, not a diagnosis. In an emergency, call 108." },
    world: { bubble: "Papa ko dhundhla dikh raha hai", eye: "Eye specialist", other: ["Skin", "Bones"], rules: "Safety rules", ai: ["AI model 1", "AI model 2"], low: "Low", typical: "Typical", high: "High", quoted: "Quoted", lens: "Lens", medicines: "Medicines", tests: "Tests", likely: "Likely bill", km: "km", quoteTitle: "Hospital quote", quoteLines: ["Cataract surgery", "Lens: charged separately", "Tests: at actuals", "Medicines: at actuals"] },
    alt: "A miniature town: a road runs from a family's home, past a signpost and a price board, to the hospitals.",
  },
  hi: {
    open: "ऐप खोलें",
    follow: "एक परिवार का सफ़र देखें",
    skip: "सीधे ऐप पर जाएँ",
    hero: { h: "जाने से पहले जानें, सही इलाज और संभावित खर्च।", p: "सेहत साथी छोटे शहरों के परिवारों को सही डॉक्टर चुनने, अस्पताल का कोटेशन जाँचने और सफ़र की योजना बनाने में मदद करता है। हिंदी या अंग्रेज़ी में।" },
    problem: { h: "कोटेशन में ₹18,000 लिखा है। क्या छूटा है, यह नहीं लिखा।", p: "गोरखपुर में पापा का मोतियाबिंद का ऑपरेशन होना है। किस डॉक्टर को दिखाएँ? क्या दाम सही है? बाद में और क्या जुड़ेगा?", fact: "2021–22 में भारत में स्वास्थ्य पर हुए कुल खर्च का 39.4% लोगों ने अपनी जेब से दिया।", src: "राष्ट्रीय स्वास्थ्य लेखा" },
    ask: { h: "जैसे घर में बोलते हैं, वैसे ही बताइए।", p: "हिंदी, अंग्रेज़ी या दोनों मिलाकर लिखें या बोलें। साथी बताता है कि किस विशेषज्ञ को दिखाएँ। यह बीमारी नहीं बताता, और इमरजेंसी में 108 पर भेजता है।" },
    check: { h: "फ़ैसला किसी एक AI के भरोसे नहीं।", p: "पहले हमारे सुरक्षा नियम इमरजेंसी पहचानते हैं। फिर दो AI मॉडल आपकी बात को अलग-अलग जाँचते हैं। दोनों सहमत न हों, तो तीसरा मॉडल फ़ैसला करता है। दाम AI तय नहीं करता।" },
    cost: { h: "कोटेशन से पहले ही संभावित खर्च जानें।", p: "प्राइवेट अस्पताल में पापा के ऑपरेशन का हमारा अनुमान ₹19,700 से ₹29,100 है। दाम किस वजह से बढ़ता या घटता है, यह भी दिखता है।", note: "यह मॉडल सरकारी दर-सूचियों पर बने सिम्युलेटेड बिलों से सीखा है, असली बिलों से नहीं। टेस्ट बिलों पर इसकी गलती 11.3% रही, साधारण दर-सूची की 18.8%।", link: "हम अनुमान कैसे लगाते हैं" },
    quote: { h: "कोटेशन में जो छूटा है, उसे पकड़ें।", p: "लेंस, दवाइयाँ और जाँच का बिल अलग से आने वाला था। इन्हें जोड़ें तो ₹18,000 करीब ₹24,190 हो जाता है। अस्पताल से क्या पूछना है, यह भी साथी लिख देता है।", link: "कोटेशन जाँचें" },
    find: { h: "सिर्फ़ ऑपरेशन नहीं, पूरे सफ़र का खर्च मिलाएँ।", p: "साथी हर अस्पताल के दाम में आना-जाना, ठहरना और दोबारा दिखाने का खर्च जोड़ता है, ताकि पता चले कि सच में सस्ता कौन सा है।", note: "OpenStreetMap से {cities} शहरों के {facilities} असली अस्पताल और क्लिनिक। यहाँ शहर चित्र है, अस्पतालों के नाम असली हैं।" },
    end: { h: "जो परेशानी है, वहीं से शुरू करें।", p: "मुफ़्त है। साइन-अप की ज़रूरत नहीं।", code: "GitHub पर कोड देखें", foot: "सेहत साथी जानकारी देता है, बीमारी की पहचान नहीं। इमरजेंसी में 108 पर कॉल करें।" },
    world: { bubble: "पापा को धुंधला दिख रहा है", eye: "आँखों के डॉक्टर", other: ["त्वचा", "हड्डी"], rules: "सुरक्षा नियम", ai: ["AI मॉडल 1", "AI मॉडल 2"], low: "कम", typical: "सामान्य", high: "ज़्यादा", quoted: "कोटेशन", lens: "लेंस", medicines: "दवाइयाँ", tests: "जाँच", likely: "संभावित बिल", km: "किमी", quoteTitle: "अस्पताल का कोटेशन", quoteLines: ["मोतियाबिंद ऑपरेशन", "लेंस: अलग से", "जाँच: जो खर्च आए", "दवाइयाँ: जो खर्च आए"] },
    alt: "एक छोटा सा शहर: सड़क परिवार के घर से शुरू होकर, रास्ते के बोर्ड और दाम के खंभों से गुज़रती हुई अस्पतालों तक जाती है।",
  },
};
export type Copy = (typeof COPY)["en"];

import type { Lang } from "./i18n";

/** Names the server stores in English. The English word stays the value sent to the API; only the label changes. */
const HI: Record<string, string> = {
  // Specialties
  Cardiology: "हृदय रोग", Dentistry: "दंत चिकित्सा", Dermatology: "त्वचा रोग", ENT: "कान, नाक, गला (ENT)",
  Endocrinology: "शुगर व हार्मोन रोग", "General Medicine": "जनरल मेडिसिन", "General Surgery": "जनरल सर्जरी",
  Nephrology: "किडनी रोग", Neurology: "दिमाग व नस रोग", "Obstetrics & Gynecology": "प्रसूति व स्त्री रोग",
  Ophthalmology: "नेत्र रोग", Orthopedics: "हड्डी व जोड़ रोग", Pathology: "पैथोलॉजी (लैब जांच)", Psychiatry: "मानसिक स्वास्थ्य",
  Radiology: "रेडियोलॉजी (स्कैन)", Urology: "मूत्र रोग", Oncology: "कैंसर रोग", Pediatrics: "बाल रोग",
  Pulmonology: "फेफड़े व सांस रोग", Gastroenterology: "पेट व लिवर रोग", Emergency: "इमरजेंसी",
  // Services
  OPD: "ओपीडी", IPD: "भर्ती सुविधा", Pharmacy: "दवा दुकान", Ambulance: "एम्बुलेंस", "Dialysis unit": "डायलिसिस यूनिट",
  "Cath lab": "कैथ लैब", ICU: "आईसीयू", NICU: "नवजात आईसीयू", MRI: "एमआरआई", "CT scan": "सीटी स्कैन", "Blood bank": "ब्लड बैंक",
  Physiotherapy: "फिजियोथेरेपी", "Home sample collection": "घर से सैंपल", "X-ray": "एक्स-रे", Ultrasound: "अल्ट्रासाउंड", Echo: "इको",
  // Languages
  English: "अंग्रेज़ी", Hindi: "हिंदी", Marathi: "मराठी", Tamil: "तमिल",
  // Treatment groups and facility types
  Consultation: "परामर्श", Diagnostic: "जांच", Procedure: "प्रक्रिया", Therapy: "थेरेपी", Surgery: "ऑपरेशन",
};

/** The name to show for a specialty, service, language or treatment group. Unknown names stay as they are. */
export const term = (lang: Lang, name: string) => (lang === "hi" ? HI[name] ?? name : name);

/** Made-up doctors are called "Sample clinician 12"; real names stay as they are. */
export const doctorName = (lang: Lang, name: string) => (lang === "hi" ? name.replace(/^Sample clinician/, "नमूना डॉक्टर") : name);

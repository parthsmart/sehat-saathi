# Follow-up question selector

The local classifier picks one of seven broad question topics for English
symptom descriptions. The groupings in `train_questions.py` are project
choices derived from the dataset labels. They have no clinical validation.
Age, urgency and referral decisions are handled separately by conversation
rules. Hindi and Hinglish have an additional topic classifier described below.

## Rebuild

Download [Symptom2Disease.csv](https://huggingface.co/datasets/NeuronZero/Symptom2Disease/blob/dfad7ade7c0c192c08ae84e01d1c10d7dafe680b/Symptom2Disease.csv)
to a local folder outside version control. From the repository root, in
an environment with NumPy, SciPy and scikit-learn, run

```sh
python backend/training/train_questions.py path/to/Symptom2Disease.csv
python -m pytest backend/tests/test_assistant_chat.py
```

The trainer checks the file digest and replaces
`backend/app/ml/question_weights.json`. It groups similar descriptions before
splitting the data. Of 1,153 distinct usable descriptions, 921 went into
training and 232 into evaluation. The top category matched 221 times.
With the runtime minimum of two known terms and score of 0.65, 199 examples
qualified and 197 matched. These figures measure agreement with the project
categories on a single split. They do not measure diagnostic accuracy,
referral quality, or how helpful patients find a question.

## Hindi and Hinglish

The paired TSV files contain synthetic, manually written examples, with
translations kept in the same split. No patient records were used. From
the repository root in PowerShell, run

```powershell
$env:PYTHONPATH = "backend"
python backend/training/train_bilingual.py
python -m pytest backend/tests/test_assistant_chat.py
```

The script fits TF-IDF logistic regression on whole words and four-character
fragments in 96 Hindi and 96 Hinglish examples, augmented with 40
single-word examples extracted from the training texts. It exports the vocabulary,
IDF and coefficients to `backend/app/ml/bilingual_weights.json` and evaluates
the runtime predictor on `eval_bilingual.tsv` and `eval_short.tsv`. Together
each language has 44 symptom descriptions and 12 nonspecific examples.
The classifier returned 41 correct Hindi topics and 37 correct Hinglish topics. Counting
appropriate abstentions, Hindi went from 51 to 53/56 and Hinglish from 50 to 49/56. It abstained on the remaining inputs. These tiny
sets share vocabulary and authorship. They cannot establish performance
with real patients or unfamiliar dialects.

The local conversation handler uses the predicted topic for clarification
and to select detail questions. It can also use explicit symptom patterns
when the model abstains. A guessed topic alone cannot select a specialist.
Emergency checks and age-aware referral rules are separate. A configured
hosted provider may answer before the local fallback is reached.

## Hospital department requests

Source — Ayush Yadav, [MEDIQ](https://doi.org/10.5281/zenodo.19204472)
under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The [pinned CSV](https://raw.githubusercontent.com/ProxyAyush/MEDIQ/00f476342caa64a3f7bce91d8692cba828882ee3/data/mediq_full.csv)
contains hospital and university chatbot queries. The source describes these
as informational interactions. The department field describes a mention,
not a clinician's recommendation. Never use it as a triage target.

Download the CSV outside version control. From the repository root in PowerShell run

```powershell
$env:PYTHONPATH = "backend"
python backend/training/train_departments.py path/to/mediq_full.csv
python -m pytest backend/tests/test_assistant_chat.py
```

The trainer selects consented queries using the source's estimated language,
relevance and user type. It normalizes and deduplicates questions and splits
by session. Only predefined department vocabulary, word fragments and a
catch-all feature enter the model. The exported weights contain no raw
queries, session IDs or chatbot responses.

Of 5,795 training examples, 788 have one of 12 supported department labels
and 5,007 fall into the other class. Only 1,548 queries contain recognized
features beyond the catch-all. Of 1,462 held-out queries, 196 have supported
labels. The classifier alone proposed 165 departments, matching 164 labels.
The lookup function with the access-intent filter and alias fallback proposed
139, matching 116. Missing labels may be incomplete. The assistant asks for
confirmation before showing a department for these lookups. Neither metric
evaluates symptom-based referrals or clinical appropriateness.

## Synthetic symptom combinations

Source — [Tulsiandhare, Multilingual Medical Symptom Triage](https://huggingface.co/datasets/Tulsiandhare/Multilingual_medical_symptom_triage).
The dataset card describes synthetic, rule-labeled research and demo data.
It supplies neither clinician-validated referrals nor follow-up questions.
No explicit redistribution license was listed. Keep the raw file outside
version control and review terms before any distribution.

Download the [pinned CSV](https://huggingface.co/datasets/Tulsiandhare/Multilingual_medical_symptom_triage/resolve/80f93a4516dbedf264c13e15ec7bc250919c999f/multilingual_medical_symptom_triage.csv). With Python 3.11 or newer and scikit-learn installed, run

```powershell
$env:PYTHONPATH = "backend"
python backend/training/train_symptom_groups.py path/to/multilingual_medical_symptom_triage.csv
python -m pytest backend/tests/test_symptom_groups.py
```

The CSV contains 13,923 rows. Translations in other scripts reuse IDs and
language labels. The original query prefixes select 8,847 distinct IDs
(2,942 English, 2,908 Hindi and 2,997 Hinglish). Stripping the demographic
prefix leaves 120 unique complaint texts. Even the Hindi templates use
English symptom terms. The application maps Hindi and Roman variants to
shared features using a manually written lexicon.

The trainer uses symptom indicators extracted from the complaint only.
The disease field supplies a mapping to ten project-defined discussion
topics. No age, gender, answers, reasoning traces, severity, clinical
outcomes or actions enter the features. An evaluation fit used 6,659
records with 2,188 held out, one entire phrasing per topic and language.
All 30 held-out phrasings matched. They encode the same ten symptom
triples as the training examples, so the score only checks template
consistency. The final model was refit on all 8,847 eligible rows.

The classifier selects a question topic with at least two signals and
a score of 0.75. The application checks literal evidence and uses separate
rules for urgency, age and reported referrals. The hand-written tests
check behavior and do not measure medical accuracy. Safety references
include NHS guidance on [headache](https://www.nhs.uk/symptoms/headaches/),
[shortness of breath](https://www.nhs.uk/symptoms/shortness-of-breath/)
and [thirst with frequent urination](https://www.nhs.uk/conditions/type-1-diabetes/symptoms/).

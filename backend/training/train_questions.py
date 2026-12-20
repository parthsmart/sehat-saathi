"""Train a broad question selector, never a disease or urgency predictor."""
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
from scipy.sparse.csgraph import connected_components
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedGroupKFold

SOURCE = "https://huggingface.co/datasets/NeuronZero/Symptom2Disease/resolve/dfad7ade7c0c192c08ae84e01d1c10d7dafe680b/Symptom2Disease.csv"
SHA = "00c14a2f38c041179d24a91de80c4b3a9d105f58982aa52e96a7226ca994dba8"
# Author-defined question families. These aren't labels supplied by clinicians.
GROUPS = {
    "skin": "Acne|Fungal infection|Impetigo|Psoriasis",
    "movement": "Arthritis|Cervical spondylosis|Varicose Veins",
    "airways": "Bronchial Asthma|Common Cold|Pneumonia",
    "digestion": "Dimorphic Hemorrhoids|gastroesophageal reflux disease|peptic ulcer disease",
    "urination": "urinary tract infection",
    "head": "Migraine",
    "general": "allergy|Chicken pox|Dengue|diabetes|drug reaction|Hypertension|Jaundice|Malaria|Typhoid",
}
labels = {v.lower(): k for k, values in GROUPS.items() for v in values.split("|")}
path = Path(sys.argv[1])
assert hashlib.sha256(path.read_bytes()).hexdigest() == SHA
rows = list(csv.DictReader(path.open(encoding="utf-8-sig")))
unique = {}
for row in rows:
    text = " ".join(re.findall("[a-z]+", row["text"].lower()))
    unique.setdefault(text, set()).add(labels[row["label"].lower().strip()])
pairs = [(x,next(iter(y))) for x,y in unique.items() if len(y)==1]
texts, targets = map(np.array,zip(*pairs))
# Keep near-duplicate wording together before fitting any predictive vocabulary.
features = TfidfVectorizer(analyzer="char_wb", ngram_range=(3,4)).fit_transform(texts)
similar = features @ features.T
_, groups = connected_components(similar >= 0.82, directed=False)
train, test = next(StratifiedGroupKFold(5, shuffle=True, random_state=42).split(texts,targets,groups))
assert not set(groups[train]) & set(groups[test])
vec = TfidfVectorizer(token_pattern=r"[a-z]{3,}", binary=True, min_df=3, stop_words="english")
x = vec.fit_transform(texts[train])
clf = LogisticRegression(C=6, max_iter=500, class_weight="balanced").fit(x, targets[train])
xt = vec.transform(texts[test])
pred = clf.predict(xt)
accept = (clf.predict_proba(xt).max(axis=1)>=0.65) & (xt.getnnz(axis=1)>=2)
stats = dict(rows=len(rows),unique=len(texts),train=len(train),test=len(test),accuracy=accuracy_score(targets[test],pred),
             macro_f1=f1_score(targets[test],pred,average="macro"),accepted=int(accept.sum()),
             accepted_correct=int((pred[accept]==targets[test][accept]).sum()))
print(stats)
artifact = dict(source=SOURCE,sha256=SHA,metrics=stats,classes=clf.classes_.tolist(),bias=clf.intercept_.tolist(),
                terms={term:[round(float(vec.idf_[i]),7), *clf.coef_[:,i].round(7).tolist()] for term,i in vec.vocabulary_.items()})
dest = Path(__file__).resolve().parents[1]/"app/ml/question_weights.json"
dest.write_text(json.dumps(artifact,sort_keys=True,separators=(",",":"))+"\n",encoding="utf8")

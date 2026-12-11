"""
Audit of model skill tags against job descriptions.

Usage:  python audit_tags.py <data_dir> <output_dir>

Standard library only. Steps:
  1. Build the gold set for each JD by parsing its requirement sentences
     (required vs nice-to-have) and checking every item against the skill list.
  2. Normalise each model tag (exact list name, known synonym, or off-list).
  3. Judge each tag right / wrong and each gold skill tagged / missed.
  4. Write labels and summary numbers, and simulate the proposed fix.
"""
import csv
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- inputs
with open(DATA / "skill-list.csv", newline="", encoding="utf-8") as f:
    SKILLS = [r["skill"].strip() for r in csv.DictReader(f) if r["skill"].strip()]
SKILL_BY_LOWER = {s.lower(): s for s in SKILLS}

with open(DATA / "job-descriptions-tagged.csv", newline="", encoding="utf-8") as f:
    JDS = list(csv.DictReader(f))

# Synonyms: a tag that names exactly one skill on the list, in another form.
# Only unambiguous mappings are listed; anything else is "off-list".
SYNONYMS = {
    "node": "Node.js",
    "js": "JavaScript",
    "excel": "Microsoft Excel",
    "postgres": "PostgreSQL",
    "financial modeling": "Financial Modelling",   # US spelling
    "ml": "Machine Learning",
    "api": "REST APIs",          # the only API skill on the list
    "social media": "Social Media Marketing",
}

# ---------------------------------------------------------------- gold set
# Every description states its skills in two templated sentences:
# one required list and one nice-to-have list.
REQUIRED_PATTERNS = [
    r"We need someone who knows (.+?)\.(?:\s|$)",
    r"You will use (.+?) every day",
    r"You must be comfortable with (.+?)\.(?:\s|$)",
    r"Required: (.+?)\.(?:\s|$)",
]
NICE_PATTERNS = [
    r"(?:^|\.\s)([^.]+?) is a plus, not a must",
    r"Bonus if you have used (.+?)\.(?:\s|$)",
    r"Nice to have: (.+?)\.(?:\s|$)",
]


def split_list(text):
    """'A, B and C' -> ['A', 'B', 'C'] (works for 1, 2 or n items)."""
    parts = re.split(r",\s*|\s+and\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def find_list(desc, patterns, jd_id, kind):
    hits = []
    for p in patterns:
        hits += re.findall(p, desc)
    if len(hits) != 1:
        raise ValueError(f"{jd_id}: expected one {kind} sentence, found {hits}")
    items = split_list(hits[0])
    for it in items:
        if it.lower() not in SKILL_BY_LOWER:
            raise ValueError(f"{jd_id}: '{it}' in {kind} sentence is not on the skill list")
    return [SKILL_BY_LOWER[it.lower()] for it in items]


def normalise(tag):
    """Return (canonical skill or None, how): how in exact / synonym / off_list."""
    t = tag.strip().lower()
    if t in SKILL_BY_LOWER:
        return SKILL_BY_LOWER[t], "exact"
    if t in SYNONYMS:
        return SYNONYMS[t], "synonym"
    return None, "off_list"


SOFT_SKILLS = {"communication", "teamwork", "leadership", "problem solving", "time management"}

# ---------------------------------------------------------------- judge
jd_rows, tag_rows, gold_rows = [], [], []
for jd in JDS:
    jid, desc = jd["jd_id"], jd["description"]
    req = find_list(desc, REQUIRED_PATTERNS, jid, "required")
    nice = find_list(desc, NICE_PATTERNS, jid, "nice-to-have")
    gold = {s: "required" for s in req} | {s: "nice" for s in nice}

    tags = [t.strip() for t in jd["model_tags"].split(";") if t.strip()]
    covered = {}          # canonical skill -> tag that covered it
    right, right_syn, wrong = [], [], []
    for t in tags:
        canon, how = normalise(t)
        if canon is None:
            mentioned = re.search(r"\b" + re.escape(t) + r"\b", desc, re.I) is not None
            kind = "soft skill" if t.lower() in SOFT_SKILLS else "other"
            verdict = "wrong_off_list"
            reason = f"not on skill list ({kind}{'; word appears in JD' if mentioned else ''})"
            wrong.append(f"{t} [off-list]")
        elif canon in covered:
            verdict, reason = "wrong_duplicate", f"duplicate of {covered[canon]}"
            wrong.append(f"{t} [duplicate]")
        elif canon in gold:
            covered[canon] = t
            verdict = "right_exact" if how == "exact" else "right_synonym"
            reason = f"{gold[canon]} skill" + ("" if how == "exact" else f"; synonym of {canon}")
            (right if how == "exact" else right_syn).append(t if how == "exact" else f"{t} (={canon})")
        else:
            verdict, reason = "wrong_not_in_jd", "on skill list but not asked for in this JD"
            wrong.append(f"{t} [not in JD]")
        tag_rows.append({
            "jd_id": jid, "title": jd["title"], "model_tag": t,
            "canonical_skill": canon or "", "verdict": verdict,
            "tier_if_right": gold.get(canon, "") if verdict.startswith("right") else "",
            "reason": reason,
        })

    for tier, lst in (("required", req), ("nice", nice)):
        for pos, s in enumerate(lst, 1):
            gold_rows.append({
                "jd_id": jid, "title": jd["title"], "skill": s, "tier": tier,
                "position_in_list": pos, "list_length": len(lst),
                "tagged": "yes" if s in covered else "no",
                "tagged_as": covered.get(s, ""),
            })

    # Second, independent way of finding the gold skills: search the text after the
    # title sentence for every list skill (longest names first). Must agree with the parser.
    body, found = desc.split(". ", 1)[1], set()
    for s in sorted(SKILLS, key=len, reverse=True):
        pat = r"(?<![\w.])" + re.escape(s) + r"(?![\w])"
        if re.search(pat, body):
            found.add(s)
            body = re.sub(pat, "#", body)
    if found != set(gold):
        raise ValueError(f"{jid}: parser and text search disagree: {found ^ set(gold)}")

    miss_req = [s for s in req if s not in covered]
    miss_nice = [s for s in nice if s not in covered]
    jd_rows.append({
        "jd_id": jid, "title": jd["title"], "company": jd["company"],
        "gold_required": "; ".join(req), "gold_nice_to_have": "; ".join(nice),
        "model_tags": "; ".join(tags),
        "right_tags": "; ".join(right + right_syn),
        "wrong_tags": "; ".join(wrong),
        "missing_required": "; ".join(miss_req),
        "missing_nice_to_have": "; ".join(miss_nice),
        "n_tags": len(tags), "n_right": len(right) + len(right_syn),
        "n_right_via_synonym": len(right_syn), "n_wrong": len(wrong),
        "n_gold_required": len(req), "n_missing_required": len(miss_req),
        "n_gold_nice": len(nice), "n_missing_nice": len(miss_nice),
    })


def write(name, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


write("labels_by_jd.csv", jd_rows)
write("labels_by_tag.csv", tag_rows)
write("labels_by_gold_skill.csv", gold_rows)

# ---------------------------------------------------------------- numbers
def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def pct(k, n):
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {100*k/n:.1f}%  (95% CI {100*lo:.0f}-{100*hi:.0f}%)"


lines = []
P = lines.append
v = Counter(r["verdict"] for r in tag_rows)
T = len(tag_rows)
right = v["right_exact"] + v["right_synonym"]
P(f"JDs audited: {len(JDS)} (all of them; no sampling)")
P(f"Skills on list: {len(SKILLS)}")
P("")
P("== TAG PRECISION (are the tags right?) ==")
P(f"Tags emitted: {T}")
P(f"Right (exact or synonym): {pct(right, T)}")
P(f"Right, exact list name only (strict): {pct(v['right_exact'], T)}")
P(f"  right via synonym: {v['right_synonym']}")
P(f"Wrong: {pct(T-right, T)}")
for k in ("wrong_off_list", "wrong_not_in_jd", "wrong_duplicate"):
    P(f"  {k}: {v[k]}")
P("")
G = gold_rows
req = [g for g in G if g["tier"] == "required"]
nic = [g for g in G if g["tier"] == "nice"]
mr = sum(g["tagged"] == "no" for g in req)
mn = sum(g["tagged"] == "no" for g in nic)
P("== MISSED SKILLS (recall) ==")
P(f"Required skills in JDs: {len(req)}; missed: {pct(mr, len(req))}")
P(f"Nice-to-have skills in JDs: {len(nic)}; missed: {pct(mn, len(nic))}")
P(f"All skills: {len(G)}; missed: {pct(mr+mn, len(G))}")
syn_tags = {(r["jd_id"], r["model_tag"]) for r in tag_rows if r["verdict"] == "right_synonym"}
sr = sum(g["tagged"] == "no" or (g["jd_id"], g["tagged_as"]) in syn_tags for g in req)
sn = sum(g["tagged"] == "no" or (g["jd_id"], g["tagged_as"]) in syn_tags for g in nic)
P("If the matcher needs exact list names (synonym tags then match nobody):")
P(f"  required effectively missed: {pct(sr, len(req))}")
P(f"  nice-to-have effectively missed: {pct(sn, len(nic))}")
P("")
P("== PER-JD VIEW ==")
any_wrong = sum(r["n_wrong"] > 0 for r in jd_rows)
any_mreq = sum(r["n_missing_required"] > 0 for r in jd_rows)
clean = sum(r["n_wrong"] == 0 and r["n_missing_required"] == 0 for r in jd_rows)
clean_all = sum(r["n_wrong"] == 0 and r["n_missing_required"] == 0 and r["n_missing_nice"] == 0
                and r["n_right_via_synonym"] == 0 for r in jd_rows)
P(f"JDs with >=1 wrong tag: {any_wrong}/50")
P(f"JDs missing >=1 required skill: {any_mreq}/50")
P(f"JDs with no wrong tag and no missed required skill: {clean}/50")
P(f"JDs fully clean (also no synonym, no missed nice-to-have): {clean_all}/50")
P("")

P("== ERROR DETAIL ==")
P("Wrong tags by tag text:")
for t, c in Counter(r["model_tag"] for r in tag_rows if r["verdict"].startswith("wrong")).most_common():
    P(f"  {t}: {c}")
P("Synonym tags:")
for t, c in Counter(f'{r["model_tag"]} -> {r["canonical_skill"]}' for r in tag_rows
                    if r["verdict"] == "right_synonym").most_common():
    P(f"  {t}: {c}")
P("Wrong list-skill tags (not in JD) by company:")
by_co = defaultdict(list)
for r in tag_rows:
    if r["verdict"] == "wrong_not_in_jd":
        by_co[next(j["company"] for j in JDS if j["jd_id"] == r["jd_id"])].append(f'{r["jd_id"]} {r["model_tag"]}')
for co, items in sorted(by_co.items()):
    n = sum(j["company"] == co for j in JDS)
    P(f"  {co}: {len(items)} of its {n} JDs -> {', '.join(items)}")
P(f"  JDs at the other companies: {sum(j['company'] not in by_co for j in JDS)}, such tags: 0")
P("Soft-skill tags: " + str(sum(r['verdict'] == 'wrong_off_list' for r in tag_rows)) + " tags in "
  + str(len({r['jd_id'] for r in tag_rows if r['verdict'] == 'wrong_off_list'})) + " JDs (max one per JD)")
P("JDs missing 0 / 1 / 2 required skills: "
  + " / ".join(str(sum(r['n_missing_required'] == k for r in jd_rows)) for k in (0, 1, 2)))
P("Missed required skills by skill:")
for t, c in Counter(g["skill"] for g in req if g["tagged"] == "no").most_common():
    P(f"  {t}: {c}")
P("")
P("Miss rate by role:")
by_role = defaultdict(lambda: [0, 0, 0, 0])
for g in G:
    i = 0 if g["tier"] == "required" else 2
    by_role[g["title"]][i] += g["tagged"] == "no"
    by_role[g["title"]][i + 1] += 1
for role, (a, b, c, d) in sorted(by_role.items()):
    P(f"  {role:28s} required {a}/{b}   nice {c}/{d}")
P("")
P("Required miss rate by number of tags emitted:")
bucket = defaultdict(lambda: [0, 0])
for r in jd_rows:
    k = r["n_tags"] if r["n_tags"] <= 3 else "4+"
    bucket[str(k)][0] += r["n_missing_required"]
    bucket[str(k)][1] += r["n_gold_required"]
for k in sorted(bucket):
    a, b = bucket[k]
    jds = sum(1 for r in jd_rows if str(r["n_tags"] if r["n_tags"] <= 3 else "4+") == k)
    P(f"  {k} tags ({jds} JDs): missed {a}/{b} required")
P("")
P("Under-tagging: tags emitted vs skills the ad asks for (required + nice):")
cmp_ = defaultdict(lambda: [0, 0, 0, 0])  # ads, required missed, required total, wrong tags
for r in jd_rows:
    g = r["n_gold_required"] + r["n_gold_nice"]
    k = "fewer" if r["n_tags"] < g else ("equal" if r["n_tags"] == g else "more")
    x = cmp_[k]
    x[0] += 1; x[1] += r["n_missing_required"]; x[2] += r["n_gold_required"]; x[3] += r["n_wrong"]
for k in ("fewer", "equal", "more"):
    a, m, t, w = cmp_[k]
    P(f"  {k:5s} tags vs skills: {a} ads, required missed {m}/{t} = {100*m/t:.1f}%, wrong tags {w}")
P("")
P("Required miss rate by position in the required list:")
pos = defaultdict(lambda: [0, 0])
for g in req:
    key = "first" if g["position_in_list"] == 1 else ("last" if g["position_in_list"] == g["list_length"] else "middle")
    pos[key][0] += g["tagged"] == "no"
    pos[key][1] += 1
for k in ("first", "middle", "last"):
    P(f"  {k}: {pos[k][0]}/{pos[k][1]}")
P("")

# ---------------------------------------------------------------- fix simulation
# Proposed fix: a deterministic validator after the model.
#  (a) map every tag to the list's canonical name using the synonym table;
#  (b) drop any tag that is not on the list;
#  (c) drop any tag whose skill name (or a synonym) does not appear in the JD text;
#  (d) drop duplicates.
ALIASES = defaultdict(list)
for a, c in SYNONYMS.items():
    ALIASES[c].append(a)


def in_text(skill, desc):
    names = [skill] + ALIASES.get(skill, [])
    return any(re.search(r"(?<![\w.])" + re.escape(n) + r"(?![\w])", desc, re.I) for n in names)


fix_tags = fix_right = fix_exact = 0
fix_dropped_right = []
for jd in JDS:
    desc = jd["description"]
    gold = set(next(r for r in jd_rows if r["jd_id"] == jd["jd_id"])["gold_required"].split("; ")) | \
           set(x for x in next(r for r in jd_rows if r["jd_id"] == jd["jd_id"])["gold_nice_to_have"].split("; ") if x)
    kept = set()
    for t in [t.strip() for t in jd["model_tags"].split(";") if t.strip()]:
        canon, how = normalise(t)
        if canon is None or canon in kept:
            continue
        if not in_text(canon, desc):
            if canon in gold:
                fix_dropped_right.append((jd["jd_id"], t))
            continue
        kept.add(canon)
    fix_tags += len(kept)
    fix_right += len(kept & gold)
P("== SIMULATED FIX: list-and-text validator on the same 50 JDs ==")
P(f"Tags kept: {fix_tags} (was {T})")
P(f"Right: {pct(fix_right, fix_tags)}  (all kept tags use exact list names)")
P(f"Correct tags wrongly dropped by validator: {len(fix_dropped_right)} {fix_dropped_right}")
P("Recall is unchanged by construction: the validator only removes or renames tags.")

(OUT / "summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))

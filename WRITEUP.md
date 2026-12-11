# Skill-tag audit: how often are the tags right?

I checked all 50 job ads, not a sample: at 50 rows, sampling saves no time and only adds error.

## 1. The check

Every ad names its skills in two sentences. One says what is required ("We need someone who knows…", "You will use… every day", "You must be comfortable with…", "Required: …"). The other says what is optional ("Bonus if you have used…", "Nice to have: …", "… is a plus, not a must"). The skills in those two sentences are my answer key: 177 required and 50 nice-to-have, all of them on the skill list.

- A tag is **right** if it is on the skill list and the ad asks for it, either as required or as nice-to-have.
- A tag is **wrong** if it is not on the list, or if it is on the list but the ad never asks for it. "Communication" counts as wrong even though every ad says good communication matters. It is not on the list, so no student can be matched on it.
- **Synonyms** ("Excel", "Node", "JS", "Postgres", "ML", "API", "Social Media", and the US spelling "Financial Modeling") each name exactly one list skill, so I count them as right. I also report them separately, because a matcher that compares exact names would match them to no one.
- A skill is **missed** if the ad asks for it and no tag covers it, synonyms included.
- **Nice-to-haves:** tagging one is right, because the ad does ask for it. I report missed nice-to-haves apart from missed required skills, because a missed required skill is the one that hides a job from a student who could do it.

**How sure I am.** I built the answer key two ways. The first parses the two sentences. The second searches the whole ad, minus its first sentence (the job title), for every skill on the list. The two agree on all 227 skills, and all 50 labelled rows were then checked one by one against their ads. The only judgement calls that move a number are the synonym rule (86% right with it, 77% without) and reading "API" as REST APIs, which affects one tag.

**Worked example: JD030** (HR Intern, Kosha Fintech). The ad says: "Required: Microsoft Excel, HR Operations and Recruiting. Interviewing is a plus, not a must."

| Model tag | Verdict | Why |
|---|---|---|
| Excel | Right (synonym) | Means Microsoft Excel, which is required. Matches no one under exact-name matching. |
| Recruiting | Right | Required. |
| HR Operations | Right | Required. |
| Blockchain | Wrong | Not in the ad. It comes from "Fintech" in the company name (failure 1). |
| Leadership | Wrong | Not on the skill list (failure 2). |
| Interviewing (untagged) | Missed | Nice-to-have: "is a plus, not a must". |

Result: 3 of 5 tags right, no required skill missed, one nice-to-have missed.

## 2. The numbers

| | Count | Rate (95% interval) |
|---|---|---|
| Tags that are right | 172 of 200 | **86%** (81–90%) |
| Right, counting only exact list names | 154 of 200 | 77% (71–82%) |
| Required skills missed | 25 of 177 | **14%** (10–20%) |
| Required skills missed, if matching needs exact names | 43 of 177 | 24% (19–31%) |
| Nice-to-have skills missed | 30 of 50 | 60% (46–72%) |
| Ads with no wrong tag and no missed required skill | 14 of 50 | 28% |

## 3. Three ways it fails

**1. It tags the company's industry, not the job (12 tags).** Every wrong tag that is a real list skill comes from four companies and matches the company's name: SAP at Orbit Logistics (4 of its 5 ads), Kubernetes at Lumen Cloud Systems (3 of 4), Blockchain at Kosha Fintech (3 of 5), Machine Learning at Nimbus AI Labs (2 of 2). The other six companies' 34 ads have none. Examples: JD004 (content writer) gets SAP, JD007 (finance) gets Kubernetes, JD030 (HR) gets Blockchain. These do the most damage: they send students to jobs they can't do.

**2. It doesn't stick to the skill list (34 tags).** Sixteen are soft skills that aren't on the list (Leadership ×7, Teamwork ×3, Problem Solving ×3, Communication ×2, Time Management ×1), never more than one per ad and probably prompted by the "good communication matters" line in every ad (this data can't prove it). The other 18 name the right skill in the wrong form: Excel ×5, Node ×4, Financial Modeling ×4, and one each of JS, Postgres, API, ML and Social Media. Examples: JD003 gets "Node" and "Leadership", JD020 gets "Excel", and JD026, a design role, gets "Leadership". Under exact-name matching these 18 count as missing, which lifts the required miss rate from 14% to 24%.

**3. It stops short: under-tagging (25 required misses in 20 ads).** The misses follow output length. In the 29 ads where the model returns fewer tags than the ad has skills, it misses 24 of 101 required skills (24%). Where the counts match, it misses 1 of 40 (3%), and where it returns more, 0 of 36. Returning fewer tags than skills forces some miss, but the other side is the useful part: in the 21 ads with as many tags or more, the 20 wrong tags came on top of the right skills, not instead of them. So the model doesn't swap skills, it stops early. JD010 (HR) returns only "Recruiting" and drops Interviewing and HR Operations; JD049 drops Customer Support and Microsoft Excel; JD043 drops REST APIs and PostgreSQL. A skill's place in the sentence makes no difference (first 7/50, middle 11/77, last 7/50). Nice-to-haves suffer most: 30 of 50 are dropped.

## 4. What I'd fix first

I'd add a check that runs on every tag after the model. It renames known synonyms to the list name. It then drops any tag that isn't on the list, and any skill whose name (or synonym) doesn't appear in the ad. This needs no change to the model itself.

**Why this first.** It deals with failures 1 and 2: the tags that send students to the wrong jobs, and the tags that match nobody. It can't add misses, since it only renames or removes tags. On these 50 ads it removes all 28 wrong tags and fixes the 18 renamed ones without dropping a correct tag. Right tags go from 86% to 100%, and required misses under exact matching fall from 24% to 14%.

**Next, a prompt fix for failure 3.** Ask the model to go through the required and nice-to-have sentences and return every skill named in them, each marked required or optional, instead of a free list. That targets the stopping-short directly and gives the matcher the required/optional split. It worked if the ads with fewer tags than skills (now 29 of 50) become rare, and the required miss rate falls from 14% toward the 3% seen where counts already match.

**How I'd know the check worked.** The 100% flatters it, because my answer key also comes from the ad text, and real ads say things like "no SQL needed". So: (1) keep this script as a regression test: precision up, misses unchanged, no correct tag dropped; (2) label about 100 new ads, with two people labelling a shared subset blind to check agreement, and compare before and after; (3) log every removed tag and read 20 a week for wrong removals. In the product, fewer matches should be flagged as irrelevant.

*Tool use: Claude (Anthropic) wrote both scripts and the text of this write-up, and did the row-by-row check of the 50 labelled rows. The labels come from parsing each ad's two skill sentences, not from a model tagging. My part: I set the task, reviewed each draft, and directed the changes: a second, independent check of the labels, plainer wording, the worked example, and splitting the misses by tag count, which exposed the under-tagging.*

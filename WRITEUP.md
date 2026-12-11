# Skill-tag audit: how often are the tags right?

I checked all 50 job ads rather than a sample. At 50 rows, sampling saves almost no time and only adds error.

## 1. The check

Every ad names its skills in two sentences. One says what is required ("We need someone who knows…", "You will use… every day", "You must be comfortable with…", "Required: …"). The other says what is optional ("Bonus if you have used…", "Nice to have: …", "… is a plus, not a must"). The skills in those two sentences are my answer key: 177 required and 50 nice-to-have, all of them on the skill list.

- A tag is **right** if it is on the skill list and the ad asks for it, either as required or as nice-to-have.
- A tag is **wrong** if it is not on the list, or if it is on the list but the ad never asks for it. "Communication" counts as wrong even though every ad says good communication matters. It is not on the list, so no student can be matched on it.
- **Synonyms** ("Excel", "Node", "JS", "Postgres", "ML", "API", "Social Media", and the US spelling "Financial Modeling") each name exactly one list skill, so I count them as right. I also report them separately, because a matcher that compares exact names would match them to no one.
- A skill is **missed** if the ad asks for it and no tag covers it, synonyms included.
- **Nice-to-haves:** tagging one is right, because the ad does ask for it. I report missed nice-to-haves apart from missed required skills, because a missed required skill is the one that hides a job from a student who could do it.

**How sure I am.** I built the answer key two ways. The first parses the two sentences. The second searches the whole ad, minus its first sentence (the job title), for every skill on the list. The two agree on all 227 skills, and every one of the 50 rows was then read by hand. The only judgement calls that move a number are the synonym rule (86% right with it, 77% without) and reading "API" as REST APIs, which affects one tag.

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

**1. It tags the company's industry, not the job (12 tags).** Every wrong tag that is a real skill on the list comes from one of four companies, and it is what the company's name suggests. Orbit Logistics ads get SAP (4 of its 5 ads), Lumen Cloud Systems ads get Kubernetes (3 of 4), Kosha Fintech ads get Blockchain (3 of 5), and Nimbus AI Labs ads get Machine Learning (2 of 2). None of the 34 ads from the other six companies has a tag like this. Examples: JD004, a content-writing role, is tagged SAP. JD007, a finance role, is tagged Kubernetes. JD030, an HR role, is tagged Blockchain. These errors do the most damage, because they send students with those skills to jobs they can't do.

**2. It doesn't stick to the skill list (34 tags).** There are two kinds. Sixteen tags are soft skills that aren't on the list at all: Leadership ×7, Teamwork ×3, Problem Solving ×3, Communication ×2 and Time Management ×1. No ad gets more than one. My guess is that they come from the "good communication matters in this team" line, which appears in all 50 ads, but this data can't prove it. The other 18 tags name the right skill in the wrong form: Excel ×5, Node ×4, Financial Modeling ×4, and one each of JS, Postgres, API, ML and Social Media. Examples: JD003 gets "Node" and "Leadership", JD020 gets "Excel", and JD026, a design role, gets "Leadership". If the matcher compares exact names, the 18 renamed tags might as well be missing. That raises the required-skill miss rate from 14% to 24%.

**3. It drops required skills (25 misses across 20 ads).** Fifteen ads lose one required skill and five lose two. JD010 (HR) is tagged only "Recruiting" and loses Interviewing and HR Operations. JD049 (customer support) loses Customer Support itself, as well as Microsoft Excel. JD043 (backend) loses REST APIs and PostgreSQL. I found no clear cause: the miss rate doesn't change with the skill's place in the sentence (first 7/50, middle 11/77, last 7/50), and misses are spread across roles and skills. Nice-to-haves fare worse (30 of 50 dropped, no pattern), and since tags don't say required or optional, the matcher can't tell them apart anyway.

## 4. What I'd fix first

I'd add a check that runs on every tag after the model. It renames known synonyms to the list name. It then drops any tag that isn't on the list, and any skill whose name (or synonym) doesn't appear in the ad. This needs no change to the model itself.

**Why this first.** It deals with failures 1 and 2: the tags that send students to the wrong jobs, and the tags that match nobody. It also can't add misses, since all it does is rename or remove tags. On these 50 ads it removes all 28 wrong tags and fixes the 18 renamed ones without dropping a single correct tag. The share of right tags goes from 86% to 100%, and required misses under exact matching fall from 24% back to 14%. Failure 3 needs a change to the prompt or the model, so it comes second.

**How I'd know it worked.** The 100% flatters the fix, because my answer key also comes from the ad text. Real ads say things like "no SQL needed", and a simple text check would keep that tag. So I would:

1. Keep this script as a regression test. Precision should go up, misses should not change, and no correct tag should be dropped.
2. Label about 100 new ads, with two people labelling a shared subset blind to check agreement, and compare tags before and after the fix.
3. Log every tag the check removes, and read 20 a week to catch wrong removals. In the product, fewer matches should be flagged as irrelevant.

*Tool use: I used Claude (Anthropic) throughout. It wrote both scripts and this write-up. It built the labels by parsing each ad's two skill sentences, not by asking a model to tag. It then checked them with a second, independent search and read all 50 rows by hand. I set the task and asked for the second check, a plainer rewrite and the worked example.*

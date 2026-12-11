# Skill-tag audit

Start with `WRITEUP.pdf`. It covers the check, a worked example, the numbers, three failure patterns and the fix, all on one page.

**Labels**
- `output/labels_by_jd.csv` has one row per ad. It lists the required and nice-to-have skills the ad asks for, the model's tags, which tags are right, which are wrong (with the reason), and which skills were missing.
- `output/labels_by_tag.csv` has one row per model tag (200 in all) with its verdict.
- `output/labels_by_gold_skill.csv` has one row per skill an ad asks for (227 in all), showing whether it was tagged.
- `output/summary.txt` has every number in the write-up, with the counts behind it.

**Code**
- `code/audit_tags.py` does the whole check. It uses plain Python with no extra packages. To rerun it:

  `python code/audit_tags.py data output`

  The script builds the answer key two independent ways and stops if they disagree on any ad. It also stops if an ad is missing its required or nice-to-have sentence, or if it names a skill that isn't on the list.
- `code/make_pdf.py` turns `WRITEUP.md` into a page you can print to PDF.

**Data:** `data/` holds the two input files, unchanged.

**Tool use:** I used Claude (Anthropic) throughout. It wrote both scripts, the write-up and this README. It built the labels by parsing each ad's two skill sentences, not by asking a model to tag. It then checked them with a second, independent search and read all 50 rows by hand. I set the task and asked for the second check, a plainer rewrite and the worked example.

# Skill-tag audit

Start with `WRITEUP.pdf`. It covers the check, the numbers, three failure patterns and the fix, all on one page.

**Labels**
- `output/labels_by_jd.csv` has one row per ad. It lists the required and nice-to-have skills the ad asks for, the model's tags, which tags I judged right, which wrong (with the reason), and which skills were missing.
- `output/labels_by_tag.csv` has one row per model tag (200 in all) with its verdict.
- `output/labels_by_gold_skill.csv` has one row per skill an ad asks for (227 in all), showing whether it was tagged.
- `output/summary.txt` has every number in the write-up, with the counts behind it.

**Code**
- `code/audit_tags.py` does the whole check. It uses plain Python with no extra packages. To rerun it:

  `python code/audit_tags.py data output`

  The script builds the answer key two independent ways and stops if they disagree on any ad. It also stops if an ad is missing its required or nice-to-have sentence, or if it names a skill that isn't on the list.
- `code/make_pdf.py` turns `WRITEUP.md` into a page you can print to PDF.

**Data:** `data/` holds the two input files, unchanged.

**Tool use:** Claude (Anthropic) wrote both scripts, which produced the labels, plus the write-up and this README, working to my instructions. I set the task, asked for a second, independent check of every label, and asked for the write-up to be rewritten in plainer language. I did not edit the text by hand.

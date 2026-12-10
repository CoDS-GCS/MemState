# Failing questions — conv0_A_full (52 WRONG of 152)

Each row links to a plain-language `trace.md` (what the answer agent saw and the PROPOSED reason it failed under MemState) and `trace.json` (the recorded pipeline for that question). **All labels are PROPOSED — need manual verification.**

## Proposed label × category

| label | cat1 | cat2 | cat3 | cat4 | total |
|---|---|---|---|---|---|
| hidden by a newer value in the same field | 1 | 5 | 0 | 6 | 12 |
| never stored | 1 | 0 | 0 | 0 | 1 |
| read but answered wrongly | 4 | 0 | 3 | 8 | 15 |
| stored but not read by the agent | 2 | 1 | 1 | 2 | 6 |
| stored without the date | 0 | 18 | 0 | 0 | 18 |
| **TOTAL** | 8 | 24 | 4 | 16 | 52 |

## Questions

| q | category | question | proposed reason | read_evidence | trace |
|---|---|---|---|---|---|
| q11 | 1 multi-hop | Where did Caroline move from 4 years ago? | read but answered wrongly | yes | [trace.md](q11/trace.md) · [trace.json](q11/trace.json) |
| q32 | 1 multi-hop | What LGBTQ+ events has Caroline participated in? | read but answered wrongly | yes | [trace.md](q32/trace.md) · [trace.json](q32/trace.json) |
| q37 | 1 multi-hop | What did Melanie paint recently? | never stored | no | [trace.md](q37/trace.md) · [trace.json](q37/trace.json) |
| q40 | 1 multi-hop | How many times has Melanie gone to the beach in 2023? | read but answered wrongly | yes | [trace.md](q40/trace.md) · [trace.json](q40/trace.json) |
| q65 | 1 multi-hop | What are some changes Caroline has faced during her transition journey? | hidden by a newer value in the same field | no | [trace.md](q65/trace.md) · [trace.json](q65/trace.json) |
| q66 | 1 multi-hop | What does Melanie do with her family on hikes? | read but answered wrongly | yes | [trace.md](q66/trace.md) · [trace.json](q66/trace.json) |
| q70 | 1 multi-hop | What transgender-specific events has Caroline attended? | stored but not read by the agent | no | [trace.md](q70/trace.md) · [trace.json](q70/trace.json) |
| q75 | 1 multi-hop | How many children does Melanie have? | stored but not read by the agent | no | [trace.md](q75/trace.md) · [trace.json](q75/trace.json) |
| q0 | 2 temporal | When did Caroline go to the LGBTQ support group? | hidden by a newer value in the same field | yes | [trace.md](q0/trace.md) · [trace.json](q0/trace.json) |
| q5 | 2 temporal | When did Melanie run a charity race? | hidden by a newer value in the same field | yes | [trace.md](q5/trace.md) · [trace.json](q5/trace.json) |
| q6 | 2 temporal | When is Melanie planning on going camping? | hidden by a newer value in the same field | yes | [trace.md](q6/trace.md) · [trace.json](q6/trace.json) |
| q9 | 2 temporal | When did Caroline meet up with her friends, family, and mentors? | stored without the date | yes | [trace.md](q9/trace.md) · [trace.json](q9/trace.json) |
| q16 | 2 temporal | When did Melanie sign up for a pottery class? | hidden by a newer value in the same field | yes | [trace.md](q16/trace.md) · [trace.json](q16/trace.json) |
| q17 | 2 temporal | When is Caroline going to the transgender conference? | stored without the date | yes | [trace.md](q17/trace.md) · [trace.json](q17/trace.json) |
| q20 | 2 temporal | When did Melanie go to the museum? | stored without the date | yes | [trace.md](q20/trace.md) · [trace.json](q20/trace.json) |
| q21 | 2 temporal | When did Caroline have a picnic? | stored without the date | yes | [trace.md](q21/trace.md) · [trace.json](q21/trace.json) |
| q26 | 2 temporal | When did Melanie read the book "nothing is impossible"? | stored without the date | yes | [trace.md](q26/trace.md) · [trace.json](q26/trace.json) |
| q28 | 2 temporal | When did Caroline go to the adoption meeting? | stored but not read by the agent | no | [trace.md](q28/trace.md) · [trace.json](q28/trace.json) |
| q29 | 2 temporal | When did Melanie go to the pottery workshop? | stored without the date | yes | [trace.md](q29/trace.md) · [trace.json](q29/trace.json) |
| q33 | 2 temporal | When did Caroline go to a pride parade during the summer? | stored without the date | yes | [trace.md](q33/trace.md) · [trace.json](q33/trace.json) |
| q36 | 2 temporal | When did Caroline join a mentorship program? | stored without the date | yes | [trace.md](q36/trace.md) · [trace.json](q36/trace.json) |
| q41 | 2 temporal | When did Caroline join a new activist group? | stored without the date | yes | [trace.md](q41/trace.md) · [trace.json](q41/trace.json) |
| q44 | 2 temporal | When is Melanie's daughter's birthday? | stored without the date | yes | [trace.md](q44/trace.md) · [trace.json](q44/trace.json) |
| q49 | 2 temporal | When did Caroline and Melanie go to a pride fesetival together? | stored without the date | yes | [trace.md](q49/trace.md) · [trace.json](q49/trace.json) |
| q53 | 2 temporal | When did Caroline apply to adoption agencies? | stored without the date | yes | [trace.md](q53/trace.md) · [trace.json](q53/trace.json) |
| q54 | 2 temporal | When did Caroline draw a self-portrait? | stored without the date | yes | [trace.md](q54/trace.md) · [trace.json](q54/trace.json) |
| q57 | 2 temporal | When did Caroline encounter people on a hike and have a negative experience? | stored without the date | yes | [trace.md](q57/trace.md) · [trace.json](q57/trace.json) |
| q58 | 2 temporal | When did Melanie make a plate in pottery class? | hidden by a newer value in the same field | yes | [trace.md](q58/trace.md) · [trace.json](q58/trace.json) |
| q62 | 2 temporal | When did Melanie go to the park? | stored without the date | yes | [trace.md](q62/trace.md) · [trace.json](q62/trace.json) |
| q63 | 2 temporal | When is Caroline's youth center putting on a talent show? | stored without the date | yes | [trace.md](q63/trace.md) · [trace.json](q63/trace.json) |
| q67 | 2 temporal | When did Caroline go biking with friends? | stored without the date | yes | [trace.md](q67/trace.md) · [trace.json](q67/trace.json) |
| q68 | 2 temporal | How long has Melanie been practicing art? | stored without the date | yes | [trace.md](q68/trace.md) · [trace.json](q68/trace.json) |
| q14 | 3 open-domain | Would Caroline still want to pursue counseling as a career if she hadn't received support growing up? | read but answered wrongly | yes | [trace.md](q14/trace.md) · [trace.json](q14/trace.json) |
| q50 | 3 open-domain | What would Caroline's political leaning likely be? | stored but not read by the agent | no | [trace.md](q50/trace.md) · [trace.json](q50/trace.json) |
| q59 | 3 open-domain | Would Caroline be considered religious? | read but answered wrongly | yes | [trace.md](q59/trace.md) · [trace.json](q59/trace.json) |
| q81 | 3 open-domain | Would Caroline want to move back to her home country soon? | read but answered wrongly | yes | [trace.md](q81/trace.md) · [trace.json](q81/trace.json) |
| q82 | 4 single-hop | What did the charity race raise awareness for? | hidden by a newer value in the same field | no | [trace.md](q82/trace.md) · [trace.json](q82/trace.json) |
| q85 | 4 single-hop | What are Caroline's plans for the summer? | hidden by a newer value in the same field | yes | [trace.md](q85/trace.md) · [trace.json](q85/trace.json) |
| q94 | 4 single-hop | What is Melanie's hand-painted bowl a reminder of? | read but answered wrongly | yes | [trace.md](q94/trace.md) · [trace.json](q94/trace.json) |
| q98 | 4 single-hop | What was discussed in the LGBTQ+ counseling workshop? | stored but not read by the agent | no | [trace.md](q98/trace.md) · [trace.json](q98/trace.json) |
| q109 | 4 single-hop | What did Mel and her kids make during the pottery workshop? | read but answered wrongly | yes | [trace.md](q109/trace.md) · [trace.json](q109/trace.json) |
| q112 | 4 single-hop | What did Mel and her kids paint in their latest project in July 2023? | hidden by a newer value in the same field | yes | [trace.md](q112/trace.md) · [trace.json](q112/trace.json) |
| q113 | 4 single-hop | What did Caroline see at the council meeting for adoption? | read but answered wrongly | yes | [trace.md](q113/trace.md) · [trace.json](q113/trace.json) |
| q116 | 4 single-hop | What inspired Caroline's painting for the art show? | hidden by a newer value in the same field | no | [trace.md](q116/trace.md) · [trace.json](q116/trace.json) |
| q121 | 4 single-hop | Who performed at the concert at Melanie's daughter's birthday? | hidden by a newer value in the same field | yes | [trace.md](q121/trace.md) · [trace.json](q121/trace.json) |
| q124 | 4 single-hop | What pets does Melanie have? | read but answered wrongly | yes | [trace.md](q124/trace.md) · [trace.json](q124/trace.json) |
| q125 | 4 single-hop | Where did Oliver hide his bone once? | read but answered wrongly | yes | [trace.md](q125/trace.md) · [trace.json](q125/trace.json) |
| q133 | 4 single-hop | What precautionary sign did Melanie see at the café? | hidden by a newer value in the same field | yes | [trace.md](q133/trace.md) · [trace.json](q133/trace.json) |
| q138 | 4 single-hop | What kind of painting did Caroline share with Melanie on October 13, 2023? | stored but not read by the agent | no | [trace.md](q138/trace.md) · [trace.json](q138/trace.json) |
| q140 | 4 single-hop | What did the posters at the poetry reading say? | read but answered wrongly | yes | [trace.md](q140/trace.md) · [trace.json](q140/trace.json) |
| q144 | 4 single-hop | How did Melanie's son handle the accident? | read but answered wrongly | yes | [trace.md](q144/trace.md) · [trace.json](q144/trace.json) |
| q151 | 4 single-hop | What did Melanie do after the road trip to relax? | read but answered wrongly | yes | [trace.md](q151/trace.md) · [trace.json](q151/trace.json) |
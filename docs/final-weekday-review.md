# Final weekday review candidate

The literal gate checks supported weekday spellings in Persian, Dari, Pashto,
and Arabic in Manual and Auto. Persian, Dari, and Pashto patterns recognize
space, zero-width non-joiner, and adjacent weekday components. The Pashto
patterns include shanbe and Friday inflections. Arabic uses the definite
article or an explicit day context and accepts vocalized text. The wording
is provisional until native speakers check it. In particular, audit اتوار,
څلورشنبه, and درې شنبه as possible variety-specific aliases. Unlisted spellings
can hide a changed weekday or cause rejection when paraphrased to a listed form.
Bare Arabic كل أحد is excluded because it can mean “everyone.” Explicit Sunday
contexts such as يوم الأحد and كل يوم أحد are still recognized.

English “May” needs a temporal cue or adjacent calendar day. A modal at the
start of a sentence does not by itself trigger the month check. Month names
outside English (including French mars and avril), unsupported weekday
spellings, and calendar changes that preserve the same set of days still
depend on the verifier. See [previous review limits](pre-freeze-review-v2.md).

Sources for the draft lists are [Beginning Pashto](https://upload.wikimedia.org/wikipedia/commons/d/dd/Beginning_Pashto_Textbook_Revised_Edition.pdf#page=79),
[Beginner’s Dari](https://theswissbay.ch/pdf/Books/Linguistics/Mega%20linguistics%20pack/Indo-European/Iranian/Dari%20Persian%2C%20Beginner%27s%20%28Wahab%29.pdf#page=60),
[Persian time vocabulary](https://www.jahanshiri.ir/fa/en/vocab-time),
and the [University of Montana Arabic weekday handout](https://www.umt.edu/world-languages-culture/arabic/resources/days-of-the-week.pdf).

The retrospective verification covers 57 offline probes and 26 stored Qwen
drafts with a permissive verifier stub (22 supported drafts accepted, four
unsupported drafts blocked). The fresh Manual and Auto evaluation awaits
the independently authored corpus and the launch record for the pinned model.
The review tag identifies the code under review. The evaluation tag is
reserved for a completed freeze manifest under the [freeze policy](validation-freeze-policy.md).

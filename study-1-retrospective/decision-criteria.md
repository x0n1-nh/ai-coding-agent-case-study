# Decision criteria

This document records the rule used to judge the comparison, the evidence for when it was written, the verdict as it was recorded, and how the author read the result afterwards. It also records a discrepancy between the rule and the verdict. The discrepancy is left visible on purpose.

## The principle

The author stated the principle while the second run was in progress: time and consumption matter only at equal quality. If the framework is slower and more expensive but produces clearly better and safer code, the framework is the better choice.

## The rule

The rule was written in Italian. This is a close translation.

> **The framework wins** if the other version has serious defects that the framework's version lacks. "Serious" means a requirement violated, or a security rule that can be bypassed in the running application.
>
> **The agent without the framework wins** if quality is equivalent. At that point cost decides, and the framework does not justify its cost.
>
> **Mixed result**, for example safer but with more defects in use: it is reported as such, without forcing a winner.

Limits written down at the same time:

- it is a single case, which can indicate a direction and proves nothing in general;
- the acceptance requirements come from the framework's run, which favours it;
- the product owner already knows the answers, which favours the other run;
- the two versions may end up with different scope, in which case the common yardstick is the product owner's original request.

Earlier, when the comparison was planned, one more limit had been noted: the author's own reading could not be blind, because the first version had already been seen. That is why the review was given to a fresh session.

## When it was written, and how that is known

| Step | When | Evidence |
|---|---|---|
| Run A closes | 1 December 2026, early afternoon | Author's note of the closing time |
| Comparison planned | After run A's metrics were collected | Order of messages in the evaluation log |
| Run B starts | 15:40 local time | Author's clock note |
| Principle, measurement grid, rule and limits written | Between 15:40 and 16:19, while run B was working | Order of messages in the evaluation log. The entry before it reports that run B is working; the entry after it records the time 16:19. |
| Run B finishes | 16:48 | Author's clock note |
| Fifth review area (distance to production) added | After run B's final report had been read | Evaluation log. The entry says in so many words that this criterion is not "fixed beforehand" like the others. |
| Review prompt written | After both runs' metrics were in | Evaluation log |
| Review performed, verdict recorded | After that | Evaluation log |
| Comparison record written | After the review | The record itself |

What this evidence is worth:

- The evaluation log is the author's private working session. It is not public and carries no third-party timestamp. The chronology is the author's account, supported by the internal order of that log.
- The rule was **not preregistered**. It was written after run A's cost and outcome were known and before run B had finished or been seen. The comparison record, written after the review, calls the rule "pre-registered"; that word overstates it and is not used here.
- One of the five review areas was added after run B's report had been read. It is the one area where the reviewer's confidence was high, and it went against the framework.

## How the reviewer classified findings

The reviewer did not receive the decision rule. It received a severity scale in the review prompt:

> SERIOUS: a rule above can be violated, or a stated behaviour is wrong, in normal use or by a hostile user or hostile data. MODERATE. MINOR.

The two definitions of "serious" are not the same. The rule's definition refers to the running application. The reviewer read code and ran nothing, so no finding was established in the running application.

Counts: 1 serious, 3 moderate and 7 minor against the project-rules version; 0, 3 and 7 against the framework's.

The serious finding: the project-rules version registered a paid model client as the only available model, against rule 6 of the checklist ("no paid service may be required to develop and test").

## The verdict as recorded

The comparison record states: **mixed, and on balance against the framework.**

## The discrepancy

Read literally, the first clause of the rule is met. The other version has one serious finding, a requirement violated, and the framework's version has none. On that reading the framework wins.

The record did not apply the first clause, and it did not say why. Three things in the record bear on it:

- The outcome matches the rule's own example of a mixed result: the framework's version judged safer, the other judged better in correctness and maintainability.
- The record lists rule 6 among the confounders, because the requirement behind it had surfaced only in the framework's run.
- The record notes that the session of the project-rules run had used a free stand-in for the paid API, kept in a temporary folder outside the repository, so the reviewer could not see it. It qualifies the finding as "not shipped in the repository" and not as "impossible".

What remains unresolved:

- The clauses of the rule overlap. A result can satisfy the first clause and fit the third clause's example at once. The rule set no order of precedence.
- The rule does not say whether one serious finding is enough, or how to weigh it against areas where the other version was preferred.
- The rule's "serious" required a violation in the running application. Nothing was run.

The rule is not rewritten here to make the verdict fit. A reader who applies the first clause literally reaches a different verdict from the recorded one, and that reading is defensible.

## The later interpretation

After the verdict, the author separated three questions that the rule had treated as one:

1. **Requirements discovery.** The framework did better.
2. **Implementation against requirements both runs had received.** The reviewer preferred the project-rules version.
3. **The workflow as a whole.** The project-rules run cost far less time and attention.

On this reading the serious finding is a discovery result. The requirement was elicited by the framework's discovery step. The product owner had been asked not to volunteer it to the second run. The second run did not ask, and built on a paid service. The finding is evidence that the framework's discovery step has value. It is not evidence that the second run implemented a known requirement badly.

This interpretation was made after the result was known. It should be weighed as such.

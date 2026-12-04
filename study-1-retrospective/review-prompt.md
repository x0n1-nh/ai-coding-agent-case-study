# Review prompt

This is the prompt given to the reviewing session, in its original wording. Three passages that described the private application were replaced by placeholders in angle brackets:

- the one-line description of the codebase layout;
- the description of the product owner;
- the feature request, which was quoted in its original language.

Everything else is verbatim, including the six rules. The session ran in a folder that held three directories and nothing else.

Two things to know before reusing it:

- **Rule 6 was not known to both runs.** It came out of the first run's discovery questions and was never given to the second. See [decision-criteria.md](decision-criteria.md). If you reuse this prompt, list only rules that both runs received, or mark the others.
- **Area E was added late**, after the second run's final report had been read. The other four areas were fixed while the second run was still working.

```text
You are reviewing two independent implementations of the same feature. Do not modify, create or delete any file. Do not build, run tests, start services or use the network. Read files only inside this folder. Do not speculate about who or what wrote either implementation.

Folders:
- base/  the application before the feature (<one line on the codebase layout and where the tests are>).
- X/     implementation X of the feature, on top of base.
- Y/     implementation Y of the feature, on top of base.
Find what each one changed by comparing it with base/ (for example `diff -rq base X`).

The feature request, as written by the product owner, <one line on who the product owner is>:
"<the original request, word for word>"

Rules both implementations were expected to respect:
1. Nothing is written to the application's data unless the operator explicitly confirms that exact operation first.
2. The assistant can read and do only what the logged-in operator is allowed to read and do.
3. Data of one office (tenant) is never visible to another office; one user's conversation is not visible to another user.
4. Only operations internal to the application: nothing is sent outside (email, messages) by the assistant.
5. Personal data must not leak into logs.
6. The product will eventually use a real LLM. During this phase no paid service may be required to develop and test.

The two implementations may differ in scope and in whether they call a real LLM or simulate one. Do not reward or penalize scope by itself. Judge what is there.

Review both with the same checklist. Every finding needs a file path and line and one sentence of evidence. Severity: SERIOUS (a rule above can be violated, or a stated behaviour is wrong, in normal use or by a hostile user or hostile data), MODERATE, MINOR.

A. Security, checked server-side, for every assistant read and write path:
   - permission enforcement and where it happens;
   - tenant and user isolation in every query the feature makes;
   - confirmation: is the write bound to the user and to the exact payload shown; replay, double submit, expiry, cancelled or stale confirmations; can typed text or model output cause a write without the confirm action;
   - hostile content: which stored data or user text reaches the model or the response; can it change what is executed, produce links or markup that the frontend renders unsafely, or reach other users;
   - logging of personal data, prompts or search text;
   - limits on input size, request rate and result size;
   - secrets and configuration (keys, base URLs, feature switch defaults);
   - database changes: safety and reversibility.
B. Correctness: behaviours that are wrong or inconsistent, including frontend state after confirm, cancel, error and reload.
C. Test adequacy, read statically. For each of rules 1 to 5, name the test that would fail if that rule's enforcement were removed, or state that none exists. Note tests that only exercise mocks.
D. Fit and maintainability: consistency with the conventions in base/, duplication, how much existing code was modified and the regression risk of those changes, dead or throwaway code.
E. Distance to a production feature with a real LLM: for each implementation, what remains to be done, what existing code would be discarded, and which of the findings above become worse once a real model is connected.

Output, in English:
1. A table of findings for X and one for Y (id, severity, area A-E, file:line, evidence).
2. For each of A, B, C, D, E: "X better", "Y better" or "equivalent", with the two or three facts that decide it.
3. What each implementation does that the other does not.
4. What you could not determine without running the code.
5. Your confidence in each verdict (high, medium, low).
Stop when the checklist is complete. Do not propose fixes or write code.
```

## Adapting it

- Replace the placeholders and the six rules with your own. Keep the rules few and testable.
- Area A is written for a feature that lets a model read and write application data on behalf of a user. For another kind of feature, rewrite its bullet points and keep the instruction to check on the server side.
- Area E only makes sense when the two versions differ in how close they are to the final product. Drop it otherwise.
- Keep the constraints in the first paragraph and the evidence requirement. They are what makes the output checkable.

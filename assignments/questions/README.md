# Øving questions — single source of truth

Each øving lives here as two org files, and this is the **only** place its text
is authored:

- `<name>.org` — the question (front-matter + the question paragraph).
- `<name>_solution.org` — the answer, in two special blocks:
  - `#+begin_goodanswer … #+end_goodanswer` — the "what a good answer contains" rubric.
  - `#+begin_examplesolution … #+end_examplesolution` — the worked example answer.

  Pandoc renders these blocks as `<div class="goodanswer">` / `<div
  class="examplesolution">`, which the student site styles as labelled boxes;
  the book injector splits on the same blocks.

These files feed **three** outputs, so you never copy the text anywhere:

1. The standalone øving **question page** and **solution page** on the student
   site (rendered from these files by `build/studentsite.py` via pandoc).
2. The **book** exam-question box in the relevant chapter (see below).

## Authoring rules

- Inside the two blocks, write sub-points as **bold lead-ins** (`*Nytten …*`),
  **not** `** headings`. Org special blocks (the book's example-solution box)
  cannot contain headings, so a `**` heading would break the book build.
- Keep exactly one `#+begin_goodanswer` block and one `#+begin_examplesolution`
  block (that is what `build/inject_oving.py` extracts).

## Wiring an øving into the book

In the chapter, the exam-question block carries only metadata and pulls the
content — it does not copy it:

```org
#+ATTR_HTML: :data-question-id straffbart-eq1
#+begin_examquestion
#+TITLE: Hvorfor er tyveri straffbart?
#+PROPERTY: chapter 11
#+PROPERTY: source Rettsøkonomi Eksamensøving 1
#+PROPERTY: points 25
#+PROPERTY: release 2026-09-01
#+PROPERTY: oving tyveri          <- links to tyveri{,_solution}.org
#+INCLUDE: "../../assignments/questions/.gen/tyveri.question.org"
#+begin_goodanswer
#+INCLUDE: "../../assignments/questions/.gen/tyveri.goodanswer.org"
#+end_goodanswer
#+begin_examplesolution
#+INCLUDE: "../../assignments/questions/.gen/tyveri.examplesolution.org"
#+end_examplesolution
#+end_examquestion
```

`build/export_to_html.sh` runs `build/inject_oving.py` first: it scans chapters
for `#+PROPERTY: oving <name>`, and writes the three heading-free fragments under
`.gen/` that the INCLUDE lines pull in. `.gen/` is generated and git-ignored —
never edit it, and never edit the solution text in the chapter. Edit the files
here.

The `release` date and `data-question-id` stay in the chapter (the date-gating
and `build/exam_release_status.py` both read them there).

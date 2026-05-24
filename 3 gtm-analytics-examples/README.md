# Prompt Engineering Playbook

Working prompts for B2B marketing and advisory operations. These are production prompts, not demonstrations. Each one is in active use or was built for a specific client engagement.

The repo is organized by use case. Every prompt includes the system prompt, an example user message, what good output looks like, and notes on the design decisions that are not obvious from reading the prompt alone.

---

## Philosophy

Most prompt engineering advice focuses on getting the model to do something. This playbook focuses on getting the model to do something consistently, at volume, inside a brand that has standards.

That distinction matters. A one-off prompt that produces good output 70% of the time is useful for personal productivity. A production prompt that produces acceptable output 95% of the time is useful for a marketing function running at scale.

The difference comes down to three things:

**Constraints over instructions.** Telling a model what not to do is often more reliable than telling it what to do. A Brand Guardian prompt that lists ten forbidden phrases will outperform one that describes the desired tone in adjectives.

**Explicit evaluation criteria.** If you cannot describe what good output looks like in terms specific enough to score it, the prompt is not ready for production. Every prompt here includes an evaluation rubric.

**Version discipline.** Prompts drift. A prompt that works in January may produce noticeably different output in June as models update. Treat prompts like code: version them, test them when models change, and document why you made the decisions you made.

---

## Structure

```
/brand-guardian
  system-prompt.md        The Brand Guardian evaluation prompt
  evaluation-rubric.md    How to score outputs against the prompt
  examples.md             Pass and fail examples with annotations

/outreach
  warm-reconnect.md       Reconnecting with a known contact after a gap
  cold-intro.md           First outreach to someone you do not know
  workshop-pitch.md       Pitching the Decomposition Workshop
  follow-up.md            Post-conversation follow-up with next step

/content
  blog-brief.md           Generating an SEO content brief from a keyword and ICP
  first-draft.md          Writing a first draft from a brief
  repurpose.md            Extracting short-form assets from long-form content
  case-study.md           Structuring a case study from interview notes

/research
  account-intelligence.md  Aggregating account research for ABM or outreach
  competitive-monitor.md   Summarizing competitor positioning changes
  synthesis.md             Synthesizing multiple sources into a decision-ready brief
```

---

## How to use this repo

Each file is self-contained. The system prompt is copy-pasteable into any Claude interface or API call. The design notes explain why the prompt is structured the way it is, which is usually more useful than the prompt itself.

For API usage, every system prompt here is written for `claude-sonnet-4-6`. If you are using a different model, test before deploying at volume.

---

## A note on the Brand Guardian

Several prompts in this repo reference a Brand Guardian system. The Brand Guardian is a centralized evaluation layer that checks AI-generated output for brand voice, tone, and messaging consistency before it is published or sent.

The Brand Guardian system prompt in `/brand-guardian` is the version built for [Pivot AI Global](https://pivotaiglobal.com). If you are adapting these prompts for your own organization, the Brand Guardian is the first thing to customize. Everything else inherits from it.

---

## Related

- [ai-marketing-orchestration](https://github.com/andrewkokes/ai-marketing-orchestration) — the framework these prompts operate inside
- [marketing-decomposition-worksheets](https://github.com/andrewkokes/marketing-decomposition-worksheets) — task classification worksheets that identify where prompts like these belong in the workflow
- [pivotaiglobal.com](https://pivotaiglobal.com)

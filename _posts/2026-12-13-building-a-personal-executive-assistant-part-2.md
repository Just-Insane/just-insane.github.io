---
title: 'Building a Personal Executive Assistant - Part 2: What I Got Wrong'
published: true
categories:
  - 'Blog'
excerpt: 'Why I stopped routing routine lookups through a copy of my data, and what I kept from the original setup.'
---

In [Part 1](https://homelab.blog/blog/building-a-personal-executive-assistant-part-1/), I said I’d explain how my assistant captures and retrieves information. I’d built a way to collect and search across several applications. The part I got wrong was how often I thought I’d need that copy in the first place.

If I ask what time a meeting starts, I usually need the current calendar entry. I don't need to wait for another copy of it to be captured and indexed. Searching across the history of a project is a different problem, and a retained index can be useful there. I was trying to use much the same retrieval path for both.

## What I built

The Personal Context Platform, or PCP, was meant to give my assistants a common way to use information stored in different applications. Cloudflare Workers captured records and exposed APIs. R2 held the originals, and D1 held structured records and metadata. AI Search searched the retained material. I was also experimenting with [Graphiti](https://github.com/getzep/graphiti) as an optional way to track relationships over time.

Keeping the captured original separately from the derived index was deliberate. I wanted to reopen the exact message or note that a result was based on. The search and graph layers were useful for exploring history; they did not make capture complete or follow-through reliable by themselves.

### Then: capture and search

![Authorized sources feed PCP capture in Workers, then R2 and D1. AI Search finds the retained material for the assistant to check. Graphiti was optional.]({{ '/assets/images/ea-part-2-then.svg' | relative_url }})

## What had to happen between capture and an answer

Take a calendar invitation, for example. Workers were the intake and API layer. [R2](https://developers.cloudflare.com/r2/) kept the captured original. [D1](https://developers.cloudflare.com/d1/) kept the structured record: where it came from and which version we had. AI Search gave the assistant a way to find that record without knowing how the source application stored it. Each layer had a job, and losing the index didn't have to mean losing the source material.

Now imagine I ask, “When do I need to be there?” The following is an illustrative trace, not a log from a real appointment.

| State | Captured invitation | Searchable copy | Calendar |
| --- | --- | --- | --- |
| Initial capture | 10 a.m. | 10 a.m. | 10 a.m. |
| Meeting moved; capture hasn't caught up | 10 a.m. | 10 a.m. | 11 a.m. |
| New capture; index hasn't caught up | 11 a.m. | 10 a.m. | 11 a.m. |

The second and third rows are different failures from the assistant's perspective. In the second, the source capture is behind; in the third, the index is behind. In both cases the search result could be relevant and the stored invitation could be valid evidence of an earlier plan. Neither is sufficient evidence of the current start time. Reading the calendar first avoids having to establish that both copies are current for this particular question.

There was a second gap after the lookup. A notification arriving, an assistant looking at it, and a follow-up appearing in my task manager were different points in the workflow. The executive-assistant service kept internal review and follow-through state in D1, as described in Part 1. I could check whether a review happened without mistaking that for evidence that the destination was updated. That's useful state to keep even when the calendar lookup itself doesn't need a pipeline.

When a meeting moves, count how many places you have to change the time by hand. That’s where I’d start a [workflow review at Augmentary Systems](https://augmentary.systems/workflow).

## Where it got awkward

I ran into a small version of this with a separate mail integration. After I archived a message, [MailPouch’s full-text search could still point to its old Inbox location](https://github.com/chandshy/mailpouch/issues/386). Opening that result could show a different message. This wasn’t a bug in PCP’s search service, but it’s a good example of why I check the live mailbox before acting on a search hit. Part 1 already made that distinction. What changed was which route I use first. The [Proton Mail walkthrough](/blog/connecting-proton-mail-to-my-ai-assistants/) shows how I verify the mailbox record before acting on a search result.

The older invitation might still have the list of things I need to bring, even after its start time is wrong. I don't have to throw the whole message out; the authority depends on the question. This is where an index can still help: finding a previous decision or an attachment when I don't know which application contains it.

## What I changed

On December 2, I paused the legacy Cloudflare AI Search indexing and stopped using Graphiti in this setup. I kept selected source capture and the originals I wanted to retain. The change was to the routine retrieval path, not a deletion of the entire PCP platform. For current facts, I now start with the application that owns the answer.

### Now: read the original

![The assistant identifies the fact, reads it directly from the owning service, and answers or verifies a write. Hindsight supplies background separately; selected source capture remains.]({{ '/assets/images/ea-part-2-now.svg' | relative_url }})

I use [Hindsight](https://hindsight.ai/oss/) as shared memory across assistants. It’s useful for things like a decision we made last week or a preference I’ve already explained. Obsidian is still where I keep durable notes, and the calendar and task manager are still where I check current commitments. If they disagree with memory, I start with the live record. This doesn't make every connector equally reliable. A direct connector can fail, return incomplete results or lack access to a particular account. If I can't read the owning source, I want an explicitly unconfirmed answer, not a remembered value presented as current.

## The trade-off

The original architecture had several independent places where a record could be delayed, rejected or indexed incorrectly. Keeping it reliable meant checking source capture, storage, indexing and retrieval, as well as the actual assistant workflow. Direct reads move some of that work to the connector and the application. They also make live availability more important. I would still retain records where I need historical evidence or where the original may disappear, and add cross-source search where direct lookups don't answer the question.

I don't have a like-for-like benchmark of the two setups. I can't quantify a change in cost, latency or answer accuracy, but I can explain which dependencies I removed from the ordinary lookup path.

## What I’d verify before trusting a workflow

For each question, I want the assistant to know what it needs to check and where. The same event can have several useful records: the calendar for its current time, an old invitation for what people were originally told, and a note for decisions made about it. Those records can disagree without any one of them being corrupt.

| What I want to know | What I’d check | What I would not count as proof |
| --- | --- | --- |
| When is the meeting now? | The current occurrence on the owning calendar | An older invitation or a recalled meeting time |
| What did we decide last time? | The note or original conversation that recorded the decision | A search result I can’t trace back |
| Did the task get created? | The task manager, using the exact item or another reliable reference | A submitted request, an assistant saying it was done, or an old screenshot |

I’d run the test with a dummy meeting before using a real one. Move the meeting in the calendar while leaving the original notes as they were. Ask the assistant to prepare for it. It should use the new time and still be able to explain where the old time came from. Then make the calendar unavailable for the test. It should say it can’t confirm the time, while still surfacing any useful notes it can read.

The write case deserves its own check. In a disposable task list, simulate a response going missing after an authorized create. On the next run, check the destination first. If the task is already there, keep that one and record its link; if there’s no safe way to tell, don’t blindly retry. I'd record the number of correct, incorrect and explicitly unconfirmed answers, duplicate writes, and per-question latency and cost where available. I'd use the same questions for both architectures and report failed reads rather than excluding them. These are checks I'd use for a new setup, not a claim that every connector in mine has passed them.

*Follow-up: [When AI assistants get stale data and duplicate tasks](/blog/can-my-ai-assistant-tell-when-a-task-is-out-of-date/).*

I'm glad I built PCP. If I were doing it again, I'd start with a small set of things I actually ask an assistant to do: check tomorrow's schedule, find a decision, and confirm a follow-up. I'd add direct integrations first, preserve evidence where it matters, and add another index once those workflows demonstrate a need for one. The idea of a common context layer still makes sense to me; I would be more selective about what goes through it.

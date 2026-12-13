---
title: 'Building a Personal Executive Assistant - Part 2: What I Got Wrong'
published: true
categories:
  - 'Blog'
excerpt: 'Why I stopped routing routine lookups through a copy of my data, and what I kept from the original setup.'
---

In [Part 1](https://homelab.blog/blog/building-a-personal-executive-assistant-part-1/), I said I’d explain how my assistant captures and retrieves information. I’d built a way to collect and search across several applications. The part I got wrong was how often I thought I’d need that copy in the first place.

If I ask what time a meeting starts, I usually need the current calendar entry. I don’t need to wait for a copy of the entry to be captured, indexed, and found again. That sounds obvious now. It wasn’t where I started.

## What I built

The Personal Context Platform, or PCP, was meant to give my assistants a common way to use information stored in different applications. Cloudflare Workers captured records and exposed APIs. R2 held the originals, and D1 held structured records and metadata. AI Search searched the retained material. I was also experimenting with [Graphiti](https://github.com/getzep/graphiti) as an optional way to track relationships over time.

The point of keeping an original was that a search hit wasn’t enough on its own. I wanted to be able to reopen the exact message or note and see what the result was based on. The separate search and graph layers were useful for exploring history. Reliable follow-through across all the applications was still a separate problem.

### Then: capture and search

![Authorized sources feed PCP capture in Workers, then R2 and D1. AI Search finds the retained material for the assistant to check. Graphiti was optional.]({{ '/assets/images/ea-part-2-then.svg' | relative_url }})

## What had to happen between capture and an answer

Take a calendar invitation, for example. Workers were the intake and API layer. [R2](https://developers.cloudflare.com/r2/) kept the captured original. [D1](https://developers.cloudflare.com/d1/) kept the structured record: where it came from and which version we had. AI Search gave the assistant a way to find that record without knowing how the source application stored it. Each layer had a job, and losing the index didn't have to mean losing the source material.

Now imagine I ask, “When do I need to be there?” Once a new time appears in the calendar, every copy can still be doing its job and still be out of date. The original in R2 is faithfully preserving what we captured. The index is correctly finding that original. None of those facts tell me whether the invitation has moved. To answer correctly, I still need someone to read the calendar.

There was a second gap after the lookup. A notification arriving, an assistant looking at it, and a follow-up appearing in my task manager were different points in the workflow. The executive-assistant service kept internal review and follow-through state in D1, as described in Part 1. I could check whether a review happened without mistaking that for evidence that the destination was updated. That's useful state to keep even when the calendar lookup itself doesn't need a pipeline.

## Where it got awkward

I ran into a small version of this with a separate mail integration. After I archived a message, [MailPouch’s full-text search could still point to its old Inbox location](https://github.com/chandshy/mailpouch/issues/386). Opening that result could show a different message. This wasn’t a bug in PCP’s search service, but it’s a good example of why I check the live mailbox before acting on a search hit. Part 1 already made that distinction. What changed was which route I use first.

The same distinction matters with a calendar. The older invitation might still have the list of things I need to bring, even after its start time is wrong. I don't have to throw the whole message out. I need the assistant to check which source owns the fact it’s answering.

## What I changed

On December 2, I paused the legacy Cloudflare AI Search indexing and stopped using Graphiti in this setup. I kept some source capture and the originals I wanted to retain. For day-to-day questions, I’m now going directly to the application that owns the answer.

### Now: read the original

![The assistant identifies the fact, reads it directly from the owning service, and answers or verifies a write. Hindsight supplies background separately; selected source capture remains.]({{ '/assets/images/ea-part-2-now.svg' | relative_url }})

I use [Hindsight](https://hindsight.ai/oss/) as shared memory across assistants. It’s useful for things like a decision we made last week or a preference I’ve already explained. Obsidian is still where I keep durable notes, and the calendar and task manager are still where I check current commitments. If they disagree with memory, I start with the live record. This doesn’t make every connector equally reliable, and it doesn’t give an assistant permission to change anything it can read.

## What I’d verify before trusting a workflow

For each question, I want the assistant to know what it needs to check and where. The same event can have several useful records: the calendar for its current time, an old invitation for what people were originally told, and a note for decisions made about it. Those records can disagree without any one of them being corrupt.

| What I want to know | What I’d check | What I would not count as proof |
| --- | --- | --- |
| When is the meeting now? | The current occurrence on the owning calendar | An older invitation or a recalled meeting time |
| What did we decide last time? | The note or original conversation that recorded the decision | A search result I can’t trace back |
| Did the task get created? | The task manager, using the exact item or another reliable reference | A submitted request, an assistant saying it was done, or an old screenshot |

I’d run the test with a dummy meeting before using a real one. Move the meeting in the calendar while leaving the original notes as they were. Ask the assistant to prepare for it. It should use the new time and still be able to explain where the old time came from. Then make the calendar unavailable for the test. It should say it can’t confirm the time, while still surfacing any useful notes it can read.

The write case deserves its own check. In a disposable task list, simulate a response going missing after an authorized create. On the next run, check the destination first. If the task is already there, keep that one and record its link; if there’s no safe way to tell, don’t blindly retry. I’d count wrong answers, duplicate tasks and gaps the assistant failed to flag. I wouldn’t count the number of records indexed. These are checks I’d use for a new setup, not a claim that every connector in mine has passed them.

I’m glad I built PCP. It showed me where retaining information helps and where it adds another service I have to maintain. If I were doing it again, I’d start with the everyday job and add storage or search when a real gap showed up.

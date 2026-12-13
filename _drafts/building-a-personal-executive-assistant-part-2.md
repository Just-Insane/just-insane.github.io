---
title: 'Building a Personal Executive Assistant - Part 2: What I Got Wrong'
published: false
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

## Where it got awkward

I ran into a small version of this with a separate mail integration. After I archived a message, [MailPouch’s full-text search could still point to its old Inbox location](https://github.com/chandshy/mailpouch/issues/386). Opening that result could show a different message. This wasn’t a bug in PCP’s search service, but it’s a good example of why I check the live mailbox before acting on a search hit. Part 1 already made that distinction. What changed was which route I use first.

The same distinction matters with a calendar. Suppose a meeting moves from 10 to 11. The original invitation may still be useful for context, but the time I should work from is the one in the current event. If the assistant can’t reach the calendar, I’d rather it tell me than give me an old time with confidence.

## What I changed

On December 2, I paused the legacy Cloudflare AI Search indexing and stopped using Graphiti in this setup. I kept some source capture and the originals I wanted to retain. For day-to-day questions, I’m now going directly to the application that owns the answer.

### Now: read the original

![The assistant identifies the fact, reads it directly from the owning service, and answers or verifies a write. Hindsight supplies background separately; selected source capture remains.]({{ '/assets/images/ea-part-2-now.svg' | relative_url }})

I use [Hindsight](https://hindsight.ai/oss/) as shared memory across assistants. It’s useful for things like a decision we made last week or a preference I’ve already explained. Obsidian is still where I keep durable notes, and the calendar and task manager are still where I check current commitments. If they disagree with memory, I start with the live record. This doesn’t make every connector equally reliable, and it doesn’t give an assistant permission to change anything it can read.

## What I’d do first next time

I’d pick one workflow, like preparing for an appointment, and run it a few times before adding infrastructure. Can the assistant find the appointment, notice it moved, pull the relevant note, and say what it couldn’t verify? If I ask it to make a change, can it check that the change landed?

Those are the things I wish I’d measured sooner. A count of indexed records wouldn’t have told me whether the assistant made it easier to get out the door at the right time.

I’m glad I built PCP. It showed me where retaining information helps and where it adds another service I have to maintain. If I were doing it again, I’d start with the everyday job and add storage or search when a real gap showed up.

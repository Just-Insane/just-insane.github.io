---
title: 'Building a Personal Executive Assistant - Part 1'
published: true
categories:
  - 'Blog'
---

*An overview of the original personal executive-assistant design: what ran where, how a follow-up moved through it, and which parts still needed proving.*

An email can change the deadline on a task without changing the task itself. I wanted an assistant that could notice the change, find the task, and work out what still needed doing, rather than leave me to reconcile two applications myself. The same problem comes up with meetings, notes, and conversations.

This is the architecture I was working towards in October 2026. Some of the components were already working individually, but I hadn't established that the entire workflow was reliable. I changed the retrieval architecture in December; [Part 2](/blog/building-a-personal-executive-assistant-part-2/) explains why. I've kept the original design here because it helps explain the trade-offs I made.

## Why build an assistant?

If you use a task manager and a notes application, you probably already have somewhere to put most of this information. At the time, I used OmniFocus for tasks and Obsidian for notes. I wanted to build on the applications I already used, rather than replace them with another task manager.

The problem is keeping the information in them up to date with everything happening elsewhere. An email might change a deadline, or a conversation might contain a decision which makes an existing task unnecessary. I still need to notice that, find the task, and update it. Having the information available in another application only helps if I remember to look there.

For example, if I am preparing for a meeting, I might need the calendar entry, an email thread, an attached document, and some previous notes. If the meeting moves or the document changes, the preparation needs to change as well. Ideally, the assistant would bring the relevant information together and work out what still needs doing, then prepare what it can or ask me for the decision it needs.

This also needs to be selective. Sending me a notification for every email would just give me more things to review. I want help with the work involved in keeping track of things, including doing useful preparation before I ask for it.

## Existing options

There are a few different ways to approach this, and I am using parts of them in this setup.

### Task managers and notes

A task manager works well once something has been turned into a task. Notes are useful for recording decisions and keeping the supporting information. The part I want help with is getting from a conversation to an appropriate task, and keeping that task connected to later changes.

I could do this with more manual reviews and links between notes, but that still leaves me maintaining all of those connections. The assistant needs to be able to read the relevant material and prepare the updates, while preserving anything I have written myself.

### Automation

Automation is useful when you know what should happen for a particular input. However, an incoming message might be a new request, a correction to an earlier one, or something that has already been dealt with. Those need different handling.

There is also the issue of what happens when an operation fails halfway through. If a task is created but the response never arrives, retrying the request could create another task. Before trying again, the system needs to check whether the original action succeeded. If it cannot determine that, it needs to retain that uncertainty.

### AI assistants

An AI assistant can help interpret the information, but it needs access to the right information in the first place. An email preview might omit the important part of a message, and the answer might be in an attachment or an older conversation which was never retrieved.

Additionally, information changes. A search result can be relevant to a question while containing an outdated answer. For my setup, I need to know where the information came from, which version was used, and whether anything important is missing.

These are the gaps I am trying to address across my applications. The existing tools provide much of what I need; building the integration gives me control over how the context and follow-up work move between them.

## The setup

The main components of the October design were:

1. Personal Context Platform (PCP), which captures and retains information from authorized sources
2. Cloudflare D1 and R2, which store the captured records and content
3. AI Search, which helps retrieve relevant information
4. dot and the executive-assistant service, which handle interpretation and follow-through
5. OmniFocus and Obsidian, where I continue to use my tasks and notes

I was also experimenting with Graphiti for relationships and changes over time; Part 2 explains what happened to that branch.

<img src="https://raw.githubusercontent.com/Just-Insane/just-insane.github.io/407747150da1d51d6b5b0b0fe713fad28dd798e0/assets/images/ea-overview.svg" width="480" alt="Authorized sources feed PCP's D1 and R2 evidence, then AI Search and evidence checks, then dot and executive-assistant follow-through. Authorized updates reach OmniFocus and Obsidian, with destination verification feeding back into follow-through. Graphiti is an optional derived branch. Source freshness and captured-record currentness are checked separately." style="max-width: 480px; width: 100%; height: auto;">

*The intended responsibilities of each part of the setup. This is an architectural overview; it does not mean that every path is working reliably end to end.*

In this post:

- [Capture and retrieval](#personal-context-platform)
- [Interpretation and follow-through](#executive-assistant)
- [Tasks, notes and delivery checks](#tasks-and-notes)
- [Permissions and corrections](#some-important-details)

### Personal Context Platform

PCP was the capture layer. Cloudflare Workers collected records and provided APIs. [R2](https://developers.cloudflare.com/r2/) stored the captured content, while [D1](https://developers.cloudflare.com/d1/) held structured records and source/revision metadata. The storage boundary was useful: I could retain the evidence without requiring the search index to remain available.

This is important when something changes. The assistant needs to be able to refer back to the information it used, while checking whether a newer version is available from the source. Keeping a copy does not automatically tell us that it is still current.

[AI Search](https://developers.cloudflare.com/ai-search/) provided discovery across the retained material. [Graphiti](https://github.com/getzep/graphiti) was an optional experiment for relationships that change over time. Neither was intended to own the original record. For example, a search result could identify a useful invitation, but the calendar was still the place to confirm the current booking. In Part 2 I explain why I stopped making those derived services part of routine retrieval.

### Executive assistant

In the original design, the conversational assistant (dot) interpreted my requests. The executive-assistant service kept internal review and follow-through state in D1: which work had been reviewed, and which actions were still outstanding. That state had a different purpose from PCP's records of what a source said.

Receiving an event, reviewing it, and completing an action are three different things. I wanted to retain that distinction across restarts. For example, accepting a request to create a task doesn't prove the task exists, and retrying after a lost response can create a duplicate.

### Tasks and notes

In this version of the setup, OmniFocus held the tasks I needed to do. Obsidian, together with my Knowledge Platform, held the notes I read and edited. The intent was to keep the assistant's internal work separate, so its processing steps didn't all end up in my task list.

When an authorized action changes something in an application, the result needs to be checked there. For notes, this includes checking that the update has reached the place where I read it. A note can be generated and published successfully while synchronization is still pending.

## One follow-up, from source to task

Suppose I’m arranging a delivery and someone replies asking me to confirm whether I’ll be home. I need the assistant to do more than find the word “delivery.” It needs to tell that this is a new request, find the event it refers to, and decide whether it belongs on a task list or needs an answer right away. If an earlier message proposed a different day, I want that kept as evidence of what was proposed, not treated as the current booking.

Here’s how I intended the original design to handle that:

| Step | System | What I need it to preserve |
| --- | --- | --- |
| Capture the message | PCP on Cloudflare Workers, with R2 and D1 | The original content, the source it came from, and the captured revision |
| Work out what changed | Executive-assistant service plus an owning-source read where needed | The difference between an old proposal, the new request and the current booking |
| Keep track of the next step | The assistant’s follow-through state in D1 | Who owns the next action, what it’s waiting on, and whether a review already handled it |
| Give me something to act on | Task manager or Obsidian, depending on what it is | One human task or one durable note rather than a second copy of the whole thread |

In this example I’d keep a task only if there was actually something left to do. The task would describe what I need to confirm and point back to the original. The internal record can keep track of processing, but it shouldn’t have me checking a second list to figure out what needs my attention.

### What happens when something changes midway?

The content, the decision and the action can all change at different times. A newer reply might say the delivery is no longer going ahead. That doesn’t make the earlier capture wrong. It makes it the wrong basis for a new action. Before making a change, the assistant should check that the source still supports it and that another worker hasn’t already handled it. If a task write returns no result, check the task manager before trying again.

I’d also keep permissions separate from interpretation. The fact that the assistant can read a delivery message and understand what it asks doesn’t let it respond automatically. It can prepare a reply or flag the next step, but the ability to send, and my agreement to use it, are separate.

This is a worked example of the design, not evidence that every route was already reliable. Part 2 takes a closer look at one of its costs: every time I added a copy between the application and the answer, I had another place to check for stale information.

I put together [a short example at Augmentary Systems](https://augmentary.systems/example) that you can try. Someone asks to move a launch from Tuesday to Thursday. Before you pick a date, what would you put in the weekly update?

## Some important details

There were several things I needed to prove before relying on this setup. I wanted each operation to have an identifiable source, an owner and a result I could check, rather than rely on a single success message from the assistant.

| Failure to test for | What would count as success |
| --- | --- |
| The same request arrives twice | One outstanding follow-up, not two tasks |
| A correction arrives while an older review is pending | The earlier decision is superseded before another write |
| A source or attachment is unavailable | The assistant identifies the missing evidence rather than assuming it was empty |
| A write returns an uncertain result | The destination is checked before attempting another write |

These are acceptance criteria for the original design, not a report that the four tests passed. Parts of capture, retrieval, review and delivery had been exercised separately. End-to-end behaviour, especially across interruptions and corrections, still needed work.

## Next steps

[Read Part 2: What I Got Wrong](/blog/building-a-personal-executive-assistant-part-2/) for a closer look at PCP, how capture and retrieval worked, and why I changed which sources I check first. Later posts will cover follow-through, permissions, and getting useful updates into tasks and notes.

The goal was to spend less time gathering context and reconciling applications, not to have more infrastructure to manage. Whether a workflow actually reduces that work is a more useful measure than how much information the assistant can access.

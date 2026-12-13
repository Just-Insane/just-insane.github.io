---
title: 'Building a Personal Executive Assistant - Part 1'
published: true
categories:
  - 'Blog'
---

*An overview of the original personal executive-assistant design: what ran where, how a follow-up moved through it, and which parts still needed proving.*

I have been working on a personal executive assistant, which brings together information from my email, calendars, tasks, and notes. I wanted a setup that could use this information to help prepare for things and follow up on outstanding work, without needing me to explain the same context every time.

In this post, we are going to look at why I am building this, the applications and services involved, and some of the problems with getting them to work together. There are already working parts of the setup, however there is still work to do before I can rely on the whole thing day to day.

## Why build an assistant?

If you use a task manager and a notes application, you probably already have somewhere to put most of this information. I use OmniFocus for tasks, and Obsidian for notes. These are useful applications, and I want to keep using them.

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

The main components are:

1. Personal Context Platform (PCP), which captures and retains information from authorized sources
2. Cloudflare D1 and R2, which store the captured records and content
3. AI Search, which helps retrieve relevant information
4. dot and the executive-assistant service, which handle interpretation and follow-through
5. OmniFocus and Obsidian, where I continue to use my tasks and notes

There is also work involving Graphiti for relationships and changes over time, which I will cover separately.

<img src="https://raw.githubusercontent.com/Just-Insane/just-insane.github.io/407747150da1d51d6b5b0b0fe713fad28dd798e0/assets/images/ea-overview.svg" width="480" alt="Authorized sources feed PCP's D1 and R2 evidence, then AI Search and evidence checks, then dot and executive-assistant follow-through. Authorized updates reach OmniFocus and Obsidian, with destination verification feeding back into follow-through. Graphiti is an optional derived branch. Source freshness and captured-record currentness are checked separately." style="max-width: 480px; width: 100%; height: auto;">

*The intended responsibilities of each part of the setup. This is an architectural overview; it does not mean that every path is working reliably end to end.*

In this post:

- [Capture and retrieval](#personal-context-platform)
- [Interpretation and follow-through](#executive-assistant)
- [Tasks, notes and delivery checks](#tasks-and-notes)
- [Permissions and corrections](#some-important-details)

### Personal Context Platform

PCP handles the source information. It retains the captured content along with enough information to identify where it came from and which revision it represents, using [D1](https://developers.cloudflare.com/d1/) and [R2](https://developers.cloudflare.com/r2/) for storage.

This is important when something changes. The assistant needs to be able to refer back to the information it used, while checking whether a newer version is available from the source. Keeping a copy does not automatically tell us that it is still current.

[AI Search](https://developers.cloudflare.com/ai-search/) is used to help find relevant material. The retained source records remain available independently of the search index, so rebuilding the index should not mean losing the originals.

[Graphiti](https://github.com/getzep/graphiti) has also been part of this work, for derived views of relationships and how they change over time. It remains optional, and its wider role is still being evaluated. The basic retrieval and follow-up paths need to work independently of it.

### Executive assistant

The conversational assistant, dot, handles interpreting my requests and deciding what is useful to do with the available information. The executive-assistant service stores its internal follow-through state in D1, including what has been reviewed and what is still waiting for something to happen.

One thing to note is that receiving an event, reviewing it, and completing an action are separate steps. If the system has accepted a request, we still need to know whether the assistant reviewed it and whether any resulting action actually happened. Keeping this state allows work to continue after a restart without treating everything as a new request.

### Tasks and notes

In this version of the setup, OmniFocus held the tasks I needed to do. Obsidian, together with my Knowledge Platform, held the notes I read and edited. The assistant's internal work stays separate, so its processing steps do not all end up in my task list.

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

## Some important details

Permissions need to be specific enough that routine preparation can happen without repeatedly asking me to approve the same read. Sending a message or changing an application needs its own authorization. A request found inside an email cannot grant that permission.

Corrections also need to carry through the system. If I change a plan, the next conversation should use the correction, and an older worker should not continue acting on the previous version. When multiple agents are involved, there needs to be one responsible writer for an action to avoid duplicate or conflicting updates.

These are some of the areas still being worked on. Parts of capture, retrieval, review, and delivery exist and have been exercised individually. End-to-end reliability is still being repaired and tested, with some work remaining in planning. Missing history and attachments, correction handling, and verification of the final result are all part of that work.

## Next steps

[Read Part 2: What I Got Wrong](/blog/building-a-personal-executive-assistant-part-2/) for a closer look at PCP, how capture and retrieval worked, and why I changed which sources I check first. Later posts will cover follow-through, permissions, and getting useful updates into tasks and notes.

For now, this is an overview of what I am building. There is still quite a bit to get working reliably, but the intended result is fairly straightforward: being able to ask for help without first having to gather and explain all of the context myself.

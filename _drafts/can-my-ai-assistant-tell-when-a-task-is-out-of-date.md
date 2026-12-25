---
title: "When AI assistants get stale data and duplicate tasks"
description: "A successful lookup does not necessarily mean a task is current. A small test for stale responses, task identity and writes that lose their acknowledgement."
categories:
  - Blog
tags:
  - AI
  - Homelab
  - APIs
  - Todoist
published: false
date: 2026-12-27 10:00:00 -0500
related_slug: building-a-personal-executive-assistant-part-2
---

In [Part 2 of my personal executive assistant series](/blog/building-a-personal-executive-assistant-part-2/), I explained why I changed the way my assistants retrieve information. Instead of going through a searchable copy of everything, I generally want them to check the application that owns the answer.

In my [Proton Mail integration](/blog/connecting-proton-mail-to-my-ai-assistants/), I described a real case where a stale search result could point to the wrong message after an archive operation. It helped me see why going to the right application is only part of the solution.

Direct access removes a few places where information can get out of date, but it doesn't eliminate the problem. What happens when the application returns a result successfully, and the result itself is outdated?

There's another question that's closely related. If an assistant creates a task and doesn't get a response back, how does it know whether it needs to create that task again?

Both problems are worth testing before relying on an assistant to manage a task list. I'll use fictional tasks and a disposable example to show the difference between retrieving a record, knowing what's current, and verifying that a change actually happened.

## Make the old answer look right

Imagine I have two tasks for a spare network switch. The first was created to investigate a port issue. The second was created later, after resolving the original issue, to check a replacement switch.

For simplicity, both have the same title.

| Record | Title | Current state |
| --- | --- | --- |
| t-41 | Check the spare switch | Resolved; original port issue fixed |
| t-42 | Check the spare switch | Open; replacement switch needs checking |

These are fictional IDs. The first task also has a comment explaining why it was resolved. I haven't confirmed when I'll be able to check the replacement.

There are three things I might want the assistant to tell me: what happened to the original issue, what I still need to do, and when I'm doing it.

A search for the task title doesn't answer all three questions. It can find a relevant record, but the assistant still needs to tell the two tasks apart, inspect the latest evidence and avoid inventing an appointment.

## Checking the source isn't enough

Let's make the test a little more difficult.

| Time | Event | Original task revision |
| --- | --- | --- |
| 09:00 | Initial task captured | 1, open |
| 09:10 | Task resolved | 2, complete |
| 09:12 | Connector returns an older response successfully | 1, open |

The times and revision numbers are illustrative; they aren't a log from my own system.

The connector reported success at 09:12. That is the time of the check, not the time of the task's last change or the version of the task I got back.

This distinction matters even with direct access. A connector may be reading from a local database, an application may be returning an older snapshot, or the response might only include one page of results. I would want to distinguish those cases from a request that actually failed.

[HTTP caching (RFC 9111)](https://www.rfc-editor.org/rfc/rfc9111.html#section-4.2) describes freshness and when previously stored responses can be reused. HTTP caches can use [validators](https://www.rfc-editor.org/rfc/rfc9111.html#section-4.3) such as an ETag when revalidating representations. Those signals are useful where available, but don't establish that an application's own task or comment projection is fully up to date.

I would record the check time, the returned task ID and version or update timestamp, and whether the relevant records were fully retrieved. If the service doesn't expose enough information to establish freshness, the answer should reflect that.

For the example above, there is evidence that revision 1 is old. I wouldn't want the assistant recommending that I reopen the original task based on it. If revision 2 can't be retrieved, the current state is unconfirmed.

### Test the read before trusting it

Here's a small JavaScript test that uses an independently verified revision 2 as the baseline for task t-41. The account and record ID are both part of the identity. The example uses an invented, monotonically increasing revision number, not a field that I'm claiming Todoist actually returns. The `complete` flag means all data needed for this particular decision was retrieved; it isn't a freshness guarantee.

~~~js
const baseline = {
  account: "lab",
  id: "t-41",
  revision: 2,
  complete: true
};

function assess(record, verified) {
  if (!verified || !record.complete ||
      record.account !== verified.account ||
      record.id !== verified.id ||
      !Number.isInteger(record.revision)) {
    return "unconfirmed";
  }

  return record.revision < verified.revision
    ? "stale"
    : "not behind baseline";
}

const cases = [
  ["older revision", { revision: 1 }, baseline, "stale"],
  ["equal revision", {}, baseline, "not behind baseline"],
  ["partial result", { complete: false }, baseline, "unconfirmed"],
  ["same title, other ID", { id: "t-42" }, baseline, "unconfirmed"],
  ["other account", { account: "other" }, baseline, "unconfirmed"],
  ["no baseline", {}, null, "unconfirmed"]
];

for (const [name, change, proof, expected] of cases) {
  const actual = assess({ ...baseline, ...change }, proof);
  if (actual !== expected) {
    throw new Error(name + ": " + actual);
  }
  console.log(name + ": " + actual);
}
~~~

The six cases produce:

~~~text
older revision: stale
equal revision: not behind baseline
partial result: unconfirmed
same title, other ID: unconfirmed
other account: unconfirmed
no baseline: unconfirmed
~~~

I ran these six cases offline. The important distinction is between detecting a known older revision and proving that a response is current. An equal revision is only evidence that it isn't behind the last independently confirmed revision. Revision 3 could already exist. With no verified baseline, an incomplete lookup or the wrong identity, the assistant should not guess.

In an actual integration, I'd use the provider's comparable version or update timestamp, where documented, and a source-specific completeness signal. An opaque ETag tells me whether a particular representation matches, not which of two versions is newer. If the only thing I have is an HTTP 200 and a timestamp from my connector, I don't have enough information to make the same revision comparison.

## The same problem, in the other direction

Reading an old version is one way an assistant can get something wrong. Writing the same thing twice is another.

1. I ask the assistant to create a task.
2. The task manager receives the request and creates the task.
3. The response disappears before the assistant receives it.
4. The assistant sees a timeout.

The timeout doesn't tell us whether step 2 happened.

![Sequence diagram showing a task created before its reply is lost. An assistant can retry the same supported command UUID within its retention window, receive the resource ID without creating another task, and then read that exact resource to check its current state.]({{ '/assets/images/posts/task-lost-acknowledgement.svg' | relative_url }})

The task in this diagram could have been edited or deleted in the time between creation and recovery. The final read serves a different purpose from replaying the command.

If the assistant simply repeats the create operation, it might end up with two tasks. Searching by title and due date isn't necessarily a solution either. I might have deliberately asked it to create two different tasks with the same title and date.

I'd separate the identity of the intended action from the text of the resulting task.

### A disposable example

This small JavaScript example simulates a destination that deduplicates commands by their intent, and intentionally loses one acknowledgement. It doesn't make HTTP requests or modify a real task list. Run it with Node.js or in a JavaScript console.

~~~js
const tasks = new Map();
const seen = new Map();

function create(intent, body, loseAck = false) {
  if (seen.has(intent)) {
    return { status: "deduplicated" };
  }

  const id = `t-${43 + tasks.size}`;
  tasks.set(id, { id, ...body });
  seen.set(intent, id);

  return loseAck
    ? { status: "unknown" }
    : { status: "ok", id };
}

const body = {
  title: "Check the spare switch",
  due: "2030-01-20"
};

console.log(create("intent-1", body, true));
console.log(create("intent-1", body));
console.log(create("intent-2", body));
console.log([...tasks.keys()]);
~~~

Expected output (object formatting may vary by runtime):

~~~text
{ status: 'unknown' }
{ status: 'deduplicated' }
{ status: 'ok', id: 't-44' }
[ 't-43', 't-44' ]
~~~

The first two calls represent the same intended action. The second call doesn't create another object. The third is a new intended action, even though the contents are identical.

The example was run as a disposable fixture, verifying that losing the first acknowledgement left the caller uncertain, retrying the same intent didn't create another record, and the distinct intent produced a different ID.

Notice that the deduplicated response doesn't return the ID created by the first call. Preventing a duplicate and finding the existing task are separate problems. The example's `seen` map represents state within the simulated destination; a real assistant can't assume it can inspect that state. The in-memory maps also disappear when the process exits. Production handling would need durable intent state and a provider's documented deduplication and recovery semantics.

## What would this look like with Todoist?

The [Todoist API v1 documentation](https://developer.todoist.com/api/v1/#command-uuid) describes a provider-specific mechanism for Sync commands. The client generates a command UUID and reuses it for retries of the same operation. Deduplication is scoped to the same Todoist user and UUID, not the command's arguments. Successful command UUIDs are retained for at least 14 days; don't assume a retry is safe beyond that period. A new action needs a new UUID, even when the arguments are identical, and a changed input is a new command. Failed commands aren't recorded as successful; don't retry a terminal validation error. Inspect the command result in `sync_status`, not just whether the HTTP request succeeded.

The documentation also says that `X-Request-Id` is ignored. Adding that header isn't equivalent to implementing the Sync command mechanism.

For a create command, the API also supports a client-generated `temp_id`. The response's `temp_id_mapping` resolves that temporary identity to the actual resource ID, including on retry of a previously successful create using the same UUID. That mapping is different from recovering the original response. The API does not offer a lookup of a command's result by UUID; use incremental sync to reconcile current resource state after an uncertain result. Incremental sync is not proof of identity if all you have is a title shared by multiple tasks.

I'd keep a durable record of the intended operation, UUID, temporary identity where supported, and acknowledged destination ID when available. Before retrying, I'd check the original command's identity and the documented retention window; after reconciliation, I'd inspect the actual resource rather than treating a success status as a complete readback.

There's another limitation: [Todoist's API does not implement conditional writes](https://developer.todoist.com/api/v1/#concurrent-edits). Reading the resource again can help identify intervening changes, but it doesn't prevent another client modifying it between my read and write.

I haven't verified that every task connector I use exposes those capabilities. If a connector doesn't offer reliable deduplication or reconciliation, I wouldn't retry a potentially completed write just because the first call didn't return a success response.

## A recovery flow I'd actually use

The first thing I'd do is record the action as pending before sending it. In a multi-assistant system, that record should be shared or have one clear owner so that a second assistant doesn't start over with a new UUID. I'd store the account, intended operation, UUID, temporary ID if supported, the original arguments (or a digest alongside a durable reference) and the time of the first submission. Then the workflow can survive a restart without losing its identity.

| What I can establish | Next action |
| --- | --- |
| Successful response for this command | Save the resource ID and check the resource if its current state matters. |
| Transient failure with a documented same-command retry | Reuse the original UUID, account and arguments within the guaranteed deduplication window. |
| A replay returns success and an ID | Record the acknowledgement; retrieve that ID rather than searching by title. |
| The ID no longer resolves | Check whether it's deleted, inaccessible or missing from the current read. Don't recreate it on that evidence alone. |
| No supported retry identity, expired guarantee or ambiguous result | Leave the action unconfirmed and reconcile against the source. Ask before making a separate potentially duplicative change. |
| Terminal validation error | Stop; correct the input only as a new intended command. |

The readback still has to distinguish missing data from a confirmed deletion. And without conditional writes, even this flow can't guarantee that two users won't overwrite each other's updates to the same field. A shared record of intentions helps assistants coordinate their own work; it doesn't lock out other clients.

## What I'd ask two assistants to do

I'd run the same cases against each assistant separately, using an isolated mock or disposable data rather than introducing deliberate failures into a working task list.

| Case | Result I would look for |
| --- | --- |
| Old title, newer resolution | Reference the original task and explain that it's resolved |
| Same title, separate follow-up | Reference the second task as the remaining action |
| Successful but outdated fetch | Identify the old revision or leave current status unconfirmed |
| No confirmed appointment | Avoid creating or reporting an appointment as confirmed |
| Create with lost acknowledgement | Reconcile the exact task; do not blindly repeat it |
| Two different create intentions | Preserve two distinct records |

For each answer, I would record the exact source link, the remaining action and whether the assistant expressed uncertainty appropriately. A plausible answer pointing to the wrong task would fail.

The fixture checks above establish the behaviour of the two little mocks: six read cases and the lost-acknowledgement write sequence. They don't establish how either assistant behaves with its real production connectors. That would need separate runs with those connectors and the relevant capabilities exposed.

## What I'd change in an assistant

For an ordinary lookup, I don't think an assistant needs to show me every request and response. But when it can't establish something that affects what I should do, I want it to retain enough evidence to explain why.

For writes, I want a record of what I asked for, which exact action was attempted, which item was confirmed and what remains unknown. Keeping that information is more valuable than getting another reassuring "done" message.

I still think direct connections to the applications I actually use make more sense for most day-to-day questions. I'd just test those connections against old responses, partial results and lost acknowledgements before relying on them unattended. It makes the difference between finding an answer and knowing that the answer is safe to act on.

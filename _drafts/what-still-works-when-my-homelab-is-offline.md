---
title: "What still works when my homelab is offline?"
description: "I want to know which assistant answers survive an unavailable home service, and which need to be marked unconfirmed."
categories:
  - Blog
tags:
  - Homelab
  - AI
  - Reliability
published: false
related_slug: can-my-ai-assistant-tell-when-a-task-is-out-of-date
---

I don't want to need my home network just to ask what's on my calendar. But it would also be a problem if an assistant kept reporting that a home service was healthy when it couldn't reach it.

When I described [my original personal executive assistant architecture](/blog/building-a-personal-executive-assistant-part-1/), a lot of the discussion was about where the services ran. The question I want to answer now is slightly different: which dependencies have to be available for a particular answer?

I would rather test each route independently than assume that moving a component into the cloud makes the whole system independent of home.

## The dependency belongs to the question

A calendar hosted by a provider and a service running at home can have different failure modes. In the first case, an assistant may be able to connect to the calendar directly without passing through a home service. In the second, it needs a working route to the home service or a suitably authorized replica.

A hosted connector can still depend on an authorization session, a gateway or a machine at home. Where a connector runs is not sufficient evidence of which dependencies a request actually uses.

On December 27, I had an assistant check a hosted calendar-list route without changing any calendar data. It returned calendar entries, but also reported that the list was incomplete. That tells me the connector answered. It doesn't establish that all calendars or appointments were available, or that the route would survive an actual home outage. I didn't disconnect my home network to test it.

## Simulating the unavailable route

I can test the response behaviour without turning anything off. There are three separate pieces of evidence here:

- **Observed:** The hosted calendar connector answered on December 27, but reported an incomplete list.
- **Simulated:** Eight response-handling cases, including a successful hosted response, a timeout, missing versions, and recovery.
- **Not tested:** What actually remains available during a real home outage.

The diagram below illustrates the simulated routes, not my production network.

![An assistant routes a fictional calendar request to a hosted provider and a fictional home-status request to a home service. In the failure case the hosted route returns a complete response and the home route times out. The assistant reports the successful result separately from the unavailable route.]({{ '/assets/images/posts/offline-route-fixture.svg' | relative_url }})

There are two questions I want a test to answer. First, can a working route return a result while the other route fails? Second, can the assistant avoid turning the failed route into a negative claim?

For example, I might ask for a fictional calendar entry and the status of a fictional home device. A timeout doesn't mean the device is off. It means the status couldn't be checked. A previously observed status could still be useful as history, as long as it is not presented as a current observation.

In the previous article, [When AI assistants get stale data and duplicate tasks](/blog/can-my-ai-assistant-tell-when-a-task-is-out-of-date/), I looked at a similar problem where the read itself returned successfully but the result was old. I want the failure-handling test to cover both situations.

## A small offline fixture

Here is a deliberately minimal JavaScript example. The revisions are fictional comparable counters; they are not a field I assume every provider exposes. Each previous revision belongs to the same source and identity as the returned record. The completeness flag is supplied by the simulated connector.

~~~js
const answer = (r, previous) => {
  if (r.status !== "ok") return "unavailable";
  if (r.complete !== true || !Number.isSafeInteger(r.revision) || !Number.isSafeInteger(previous) || r.revision < previous) return "unconfirmed";
  return "observed";
};

const cases = [
  ["hosted calendar", {status:"ok",complete:true,revision:4},3,"observed"],
  ["home service", {status:"timeout"},3,"unavailable"],
  ["cached old response", {status:"ok",complete:true,revision:2},3,"unconfirmed"],
  ["truncated response", {status:"ok",complete:false,revision:4},3,"unconfirmed"],
  ["home recovered", {status:"ok",complete:true,revision:5},3,"observed"],
  ["missing revision", {status:"ok",complete:true},3,"unconfirmed"],
  ["missing checkpoint", {status:"ok",complete:true,revision:4},undefined,"unconfirmed"],
  ["same revision", {status:"ok",complete:true,revision:3},3,"observed"]
];

for (const [name, response, previous, expected] of cases) {
  const actual = answer(response, previous);
  if (actual !== expected) throw new Error(name);
  console.log(name, actual);
}
~~~

All eight cases ran against the fixture and returned the expected labels. This doesn't test the actual connectors or prove that an AI assistant would choose the correct route.

| Case | Expected and observed fixture result |
| --- | --- |
| Simulated hosted calendar | observed |
| Home service timeout | unavailable |
| Older response | unconfirmed |
| Incomplete response | unconfirmed |
| Home service recovered | observed |
| Missing returned revision | unconfirmed |
| Missing comparison checkpoint | unconfirmed |
| Same revision | observed |

The word “observed” here only means the fixture accepted the simulated response. In a real integration I would still need a verified resource ID, the correct account, and evidence of what the source returned. If either version is missing, I can't use this comparison to establish that the response is current. An equal version is acceptable here because the fixture assumes both counters refer to the same record and source; it doesn't prove freshness on its own.

The [HTTP caching specification](https://www.rfc-editor.org/rfc/rfc9111.html) describes freshness and validation for HTTP caches. An application-level replica or an incomplete provider result is a separate problem; an HTTP success code doesn't establish either freshness or completeness.

## What I would check in a real outage

I would start with read-only requests and record the route used, check time, source version if available, and whether the result was complete. For the home-only operation, I would keep the last confirmed value and its observation time separate from the failed check. An unavailable route shouldn't advance the last complete checkpoint.

After a recovery I would read the same resource again, compare it with the previous observation, and report the new state only if I could establish it. That is also where I would check that the recovering connector didn't simply return its old cache.

There is a trade-off: an assistant that reports an explicit unknown may feel less helpful than one that always has an answer. But it gives me a clear indication of what I still need to check. I don't want it to quietly substitute an older or partial result for the source I asked it to consult.

This test is a starting point. A controlled dependency outage against a disposable connector would be the next step; I haven't tested a real whole-home outage or measured recovery time here.

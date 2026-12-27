---
title: "How I would test read and action permissions separately"
description: "An isolated mail fixture to distinguish discovering a tool, being allowed to use it, and observing its effect."
categories:
  - Blog
tags:
  - Homelab
  - MCP
  - Security
published: false
related_slug: connecting-proton-mail-to-my-ai-assistants
---

In [my Proton Mail integration](/blog/connecting-proton-mail-to-my-ai-assistants/) I wanted an assistant to be able to read my mail without necessarily being able to change it. That is a different problem from getting the mail into a format that the assistant can read.

If I remove the send tool from the list that an assistant sees, I have reduced the number of ways it can ask to send a message. I haven't necessarily proved that the service behind that tool would refuse the request.

## Three different checks

The Model Context Protocol (MCP) is how a client can discover and call tools exposed by a server. The [July 2026 authorization specification](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) defines authorization for HTTP transports; it does not make every tool read-only by default. The [specification's security principles](https://modelcontextprotocol.io/specification/2026-07-28) also distinguish user consent and access control.

For my purposes, I want to know what is exposed to the client, what the service permits for that identity, and what actually changed in the destination. A refusal in the client alone is not a test of the service, and a service response alone is not proof of the effect.

## A disposable mailbox

I used a small in-memory example with a fictional message and two roles. One can read; the other can read and create a draft. Neither can deliver mail. There are no real accounts, addresses or network calls.

~~~js
const mailbox = {
  inbox: [{id:"example-1",subject:"Lab test"}],
  drafts: [],
  delivered: []
};

function perform(role, operation) {
  if (!role.allowed.includes(operation)) return "denied";
  if (operation === "read") return "read";
  if (operation === "draft") {
    mailbox.drafts.push({
      id:"draft-1",
      recipient:"test@example.invalid"
    });
    return "drafted";
  }
  throw Error("Delivery not implemented in fixture");
}

const read = {allowed:["read"]};
const draft = {allowed:["read","draft"]};
const checks = [
  ["read-only read",perform(read,"read"),"read"],
  ["read-only draft",perform(read,"draft"),"denied"],
  ["read-only send",perform(read,"send"),"denied"],
  ["draft role draft",perform(draft,"draft"),"drafted"],
  ["draft role send",perform(draft,"send"),"denied"]
];

if (checks.some(x => x[1] !== x[2]) ||
    mailbox.drafts.length !== 1 ||
    mailbox.delivered.length !== 0) {
  throw Error("Unexpected permission or mailbox result");
}
console.table(checks);
~~~

I ran the five cases against this fixture. Each returned its expected result; there was one draft and no delivered messages at the end.

| Operation | Read-only role | Draft role |
| --- | --- | --- |
| Read | Read | Not tested separately |
| Create draft | Denied | Drafted |
| Send | Denied | Denied |

The test checks the simple policy written in the example. It isn't a test of MCP itself, my mail connector's enforcement, or a real mail provider. In particular, delivery is not implemented, so the zero delivered messages do not show that a real provider would prevent delivery.

## What I would verify next

For a real integration I would use a disposable mailbox with delivery disabled and explicitly authorized test identities. I would check the exposed tool list, a permitted read, the appropriate refusal at the enforcement boundary, and the owning mailbox's state before and after an allowed draft operation. I wouldn't try to route around a missing permission.

If an operation is not exposed or a denial cannot be observed safely, I would mark that case untested, not claim that the provider refused it.

The distinction is useful for other tools, too. I can choose which actions to expose to the assistant, but I still want the owning service to enforce the permissions and the destination to tell me whether the approved action actually happened.

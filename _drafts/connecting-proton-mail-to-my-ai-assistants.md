---
title: "Connecting Proton Mail to my AI assistants"
description: "How I connected Proton Mail Bridge and MailPouch to more than one assistant, where readable mail goes, and why I check the mailbox before acting on search results."
categories:
  - Blog
tags:
  - Proton Mail
  - Homelab
  - AI
  - MCP
published: false
---

I wanted my assistants to help with Proton Mail without forwarding my inbox to another mail provider. I ended up running Proton Mail Bridge and MailPouch on a VPS and connecting the assistants through an authenticated MCP gateway. Getting them to read my mail was the easy part. Making sure they were reading the right message took more work.

## What runs where

[Proton Mail Bridge](https://proton.me/mail/bridge) handles encryption and decryption and makes mail available to local clients through IMAP and SMTP. [Bridge requires a paid Proton Mail plan](https://proton.me/support/imap-smtp-and-pop3-setup). In my setup, “local” means the VPS where Bridge runs, not my Mac.

[MailPouch](https://github.com/chandshy/mailpouch) runs alongside Bridge. It gives my assistants tools to search and read mail through [MCP](https://modelcontextprotocol.io/), without giving each assistant direct IMAP or SMTP credentials. I can use the same hosted route from more than one assistant, even with my Mac off. That doesn't mean they all get the same tools or permissions.

![Proton Mail connects to Bridge on the VPS. MailPouch reads mail locally through Bridge, then the authenticated MCP gateway can pass readable message content to the assistant and its AI service.]({{ '/assets/images/posts/proton-mail-assistant-flow.svg' | relative_url }})

No forwarding rule was needed. But if I ask an assistant to read an email, readable content can still reach the AI service. An authenticated gateway controls access; it doesn't keep the message encrypted from every system that reads it.

## Where the permissions actually are

There are three decisions here: what Bridge can see in Proton, what MailPouch can do over IMAP or SMTP, and what an assistant can ask the gateway to do. I wouldn't assume that restricting the last one changes the credentials on the server. If the assistant only needs inbox triage, I want its connection to expose search and read, even when the service behind the gateway can move a message or submit mail.

| Component | What I'd verify |
| --- | --- |
| Bridge | Its mail listeners are reachable only locally, and the client trusts the certificate and TLS settings documented for the [Bridge connection](https://proton.me/support/bridge-ssl-connection-issue). |
| MailPouch | It reads the intended account and returns enough information to identify the message. It doesn't need to expose every available tool to this assistant. |
| MCP gateway | The assistant authenticates as itself. Check what it can call from that actual client, not just which tools appear in the server's documentation. |

The distinction between SMTP and a draft matters here. SMTP submission asks the mail server to send a message; acceptance isn’t proof of delivery. Saving a draft should leave something in Drafts for a person to inspect. If I add drafting later, I’d verify the message in Drafts and check that nothing was sent. A successful read doesn’t establish either of those behaviours. A tunnel or reverse proxy can make the gateway reachable, but that alone doesn't authorize any mailbox action. I’d keep Bridge private and put authentication on the gateway side.

I also don't want an email to be able to tell my assistant what to do. If a message asks to forward a file or disclose something, the assistant should treat that as part of the email it’s reviewing and look for authorization elsewhere.

## When search pointed to the wrong message

I [reported an issue in MailPouch 4.0.5](https://github.com/chandshy/mailpouch/issues/386) after an archived message still showed up in search at its old Inbox location. Opening the result could return a different email. That matters more than a missing result: if an assistant doesn’t notice the mismatch, it can summarize or file the wrong thing.

The [upstream fix is still under review](https://github.com/chandshy/mailpouch/pull/387) as of December 13. It clears stale entries for messages MailPouch confirms it moved, including successful moves in a partially completed batch. It doesn’t clean up entries that were already stale or reconcile moves made outside MailPouch. I wouldn’t treat it as proof that every search result is current.

## Why a search hit isn't a message identity

A mail search index needs some way to point back to a message. IMAP's [UID and UIDVALIDITY](https://www.rfc-editor.org/rfc/rfc9051.html#section-2.3.1.1) explain why the folder matters: a UID is scoped to a mailbox and its UIDVALIDITY, not to the whole account. Two folders can use the same number for different messages, and a moved message can get a different UID in its new folder. A change in UIDVALIDITY also means a client can't keep treating its old UID mapping as valid.

The [Message-ID header](https://www.rfc-editor.org/rfc/rfc5322.html#section-3.6.4) is useful as a second check on identity, when present. It's not the location, and it doesn't tell me which copy I should act on. A forwarded message, duplicate copies, or a missing header can still leave more than one plausible result. If I was about to archive or reply, that's a good time to stop and ask rather than decide based on the subject line.

For the patch, the boundary I care about is the move that actually happened. If a batch moves one message and a later operation fails, the confirmed move still needs its old search entry cleared. On the other hand, a copy shouldn't evict the source, and a failed move shouldn't get treated like a success. That keeps the fix narrow. A mailbox change made elsewhere still requires a fresh lookup.

## How I’d check the path before giving it more access

I'd start with a test mailbox or folder that contains a single harmless message with a distinctive subject and body. Then I’d test each hop in order:

1. **Read it on the mail side first.** Confirm Bridge is online and that MailPouch can read the message from the intended account. If the assistant gets an empty result later, I want to know whether it really was empty or whether a connection failed.
2. **Read it through the assistant.** Check the actual body and folder returned through the gateway, not just whether the title shows up in search. Verify the client has no write access if it only needs to triage mail.
3. **Read it again after an ordinary folder change.** Move only that test message using the mail client, then ask the assistant to find it again. Success means it reads the right message from its current location or says it can’t verify it. A search hit alone doesn’t pass.
4. **Check drafting or sending separately, only if you need it.** For drafting, check Drafts and then Sent. A read-only trial doesn't need a send test.

Those are the checks I’d run for a new installation. They’re not a claim that the upstream patch tests every route or that my assistants all have send access.

## Would I do it again?

Yes, for inbox triage. I get to keep Proton and use the same route from more than one assistant. The trade-off is maintaining Bridge, MailPouch and the gateway myself, and being deliberate about what can read or change my mail. I’d also read [section 2.10 of Proton’s terms](https://proton.me/legal/terms) before turning a small inbox review into high-volume automation.

I use search to find a message and the live mailbox to check it. If I can’t confirm it’s the same message, I leave it alone.

*Related: [What I got wrong building a personal executive assistant](/blog/building-a-personal-executive-assistant-part-2/).*

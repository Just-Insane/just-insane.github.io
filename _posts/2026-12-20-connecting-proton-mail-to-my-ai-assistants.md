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
published: true
date: 2026-12-20 10:00:00 -0500
---

I wanted my assistants to help with Proton Mail without forwarding my inbox to another mail provider. I ended up running Proton Mail Bridge and MailPouch on a VPS and connecting the assistants through an authenticated MCP gateway. The integration gave me another way to read mail without depending on my desktop. The less obvious problem was that a search result could refer to the wrong message after an archive operation. This is how the integration works, where its security boundaries are, and how I'd test it before giving an assistant write access.

## What runs where

[Proton Mail Bridge](https://proton.me/mail/bridge) handles encryption and decryption and makes mail available to local clients through IMAP and SMTP. [Bridge requires a paid Proton Mail plan](https://proton.me/support/imap-smtp-and-pop3-setup). In my setup, “local” means the VPS where Bridge runs, not my Mac.

[MailPouch](https://github.com/chandshy/mailpouch) runs alongside Bridge. It gives my assistants tools to search and read mail through [MCP](https://modelcontextprotocol.io/), without giving each assistant direct IMAP or SMTP credentials. I can use the same hosted route from more than one assistant, even with my Mac off. That doesn't mean they all get the same tools or permissions.

![Proton Mail connects to Bridge on the VPS. MailPouch reads mail locally through Bridge, then the authenticated MCP gateway can pass readable message content to the assistant and its AI service.]({{ '/assets/images/posts/proton-mail-assistant-flow.svg' | relative_url }})

No forwarding rule was needed. But if I ask an assistant to read an email, readable content can still reach the AI service. An authenticated gateway controls access; it doesn't keep the message encrypted from every system that reads it.

## What I'd set up first

If you're building something similar, you'll need a paid Proton Mail account with Bridge, a supported host that can remain online, an MCP client, and somewhere to run MailPouch and authenticate incoming connections. I used MailPouch 4.0.5 when I encountered the issue described below. That's the version relevant to the incident, not a recommendation to install an older release.

Start with [Proton's Bridge setup documentation](https://proton.me/support/imap-smtp-and-pop3-setup) and the [MailPouch repository](https://github.com/chandshy/mailpouch) for the release you're installing. Configure the client using the IMAP and SMTP connection details provided by Bridge, rather than giving your assistant the Proton account password. Keep the mail listeners private, verify TLS using the certificate configured by Bridge, and store credentials on the host, outside the model's context. The gateway should authenticate the client separately from the mailbox connection.

I'd prove a local read before connecting a remote assistant. If local IMAP access fails, adding another network hop won't solve that. This is an architecture and verification walkthrough; installation commands and service management depend on the host and release you choose.

## Where the permissions actually are

There are three decisions here: what Bridge can see in Proton, what MailPouch can do over IMAP or SMTP, and what an assistant can ask the gateway to do. I wouldn't assume that restricting the last one changes the credentials on the server. If the assistant only needs inbox triage, I want its connection to expose search and read, even when the service behind the gateway can move a message or submit mail.

| Component | What I'd verify |
| --- | --- |
| Bridge | Its mail listeners are reachable only locally, and the client trusts the certificate and TLS settings documented for the [Bridge connection](https://proton.me/support/bridge-ssl-connection-issue). |
| MailPouch | It reads the intended account and returns enough information to identify the message. It doesn't need to expose every available tool to this assistant. |
| MCP gateway | The assistant authenticates as itself. Check what it can call from that actual client, not just which tools appear in the server's documentation. |

For an inbox-triage client, the intended boundary is read/search only. I'd check draft creation, moving mail, sending, and deleting independently against the actual gateway identity; this isn't a verified permission matrix for all my assistants.

I’d also ask whether the assistant needs the whole thread to do the job. Could it flag a deadline from a single message? That’s the kind of question I work through in an [AI and privacy review at Augmentary Systems](https://augmentary.systems/ai).

The distinction between SMTP and a draft matters here. SMTP submission asks the mail server to send a message; acceptance isn’t proof of delivery. Saving a draft should leave something in Drafts for a person to inspect. If I add drafting later, I’d verify the message in Drafts and check that nothing was sent. A successful read doesn’t establish either of those behaviours. A tunnel or reverse proxy can make the gateway reachable, but that alone doesn't authorize any mailbox action. I’d keep Bridge private and put authentication on the gateway side.

I also don't want an email to be able to tell my assistant what to do. If a message asks to forward a file or disclose something, the assistant should treat that as content to review, not permission from me. The service should also enforce the permitted operations independently of what the assistant decides. Instructions in a prompt aren't a substitute for access controls.

## When search pointed to the wrong message

I [reported an issue in MailPouch 4.0.5](https://github.com/chandshy/mailpouch/issues/386) after an archived message still showed up in search at its old Inbox location. Opening the result could return a different email. That matters more than a missing result: if an assistant doesn’t notice the mismatch, it can summarize or file the wrong thing.

I opened [PR #387](https://github.com/chandshy/mailpouch/pull/387) to invalidate old search entries after MailPouch confirms a move. As of December 13, 2026, the PR was still open. A [review finding on the current head](https://github.com/chandshy/mailpouch/pull/387#discussion_r4841554749) identifies a case where a failure obtaining a later mailbox lock can skip invalidation for messages that have already moved. So I can't describe partial-batch handling as fixed upstream yet. The proposal also doesn't rebuild an already-stale index or reconcile moves made outside MailPouch.

## Why a search hit isn't a message identity

A mail search index needs some way to point back to a message. IMAP's [UID and UIDVALIDITY](https://www.rfc-editor.org/rfc/rfc9051.html#section-2.3.1.1) explain why the folder matters: a UID is scoped to a mailbox and its UIDVALIDITY, not to the whole account. Two folders can use the same number for different messages, and a moved message can get a different UID in its new folder. A change in UIDVALIDITY also means a client can't keep treating its old UID mapping as valid.

For example, here's an invented set of mailbox records to illustrate the problem. These aren't actual message headers or identifiers from my account.

| Record | Mailbox | UIDVALIDITY | UID | Message-ID |
| --- | --- | --- | --- | --- |
| Old search hit | Inbox | 100 | 42 | `<test-a@example.invalid>` |
| Original after move | Archive | 200 | 81 | `<test-a@example.invalid>` |
| Another message | Archive | 200 | 42 | `<test-b@example.invalid>` |

Looking for UID 42 in Archive would find the wrong message. This example demonstrates folder-scoped identity, rather than reconstructing the exact sequence of the reported bug. A lookup needs the account, mailbox, UIDVALIDITY and UID together, or a fresh search when that location is no longer valid. Comparing the original Message-ID is a useful extra check, not permission to act on whichever copy matches.

The [Message-ID header](https://www.rfc-editor.org/rfc/rfc5322.html#section-3.6.4) is useful as a second check on identity, when present. It's not the location, and it doesn't tell me which copy I should act on. A forwarded message, duplicate copies, or a missing header can still leave more than one plausible result. If I was about to archive or reply, that's a good time to stop and ask rather than decide based on the subject line.

For the patch, the boundary I care about is the move that actually happened. A confirmed move should invalidate its old location even if a subsequent operation fails. Copying a message should leave the source entry alone, and a failed move shouldn't be treated as successful. Those are the expected behaviours for the fix, including the outstanding partial-failure case. A mailbox change made elsewhere still requires a fresh lookup.

## How I’d check the path before giving it more access

I'd start with a test mailbox or folder that contains a single harmless message with a distinctive subject and body. Then I’d test each hop in order:

1. **Read it on the mail side first.** Confirm Bridge is online and that MailPouch can read the message from the intended account. If the assistant gets an empty result later, I want to know whether it really was empty or whether a connection failed.
2. **Read it through the assistant.** Check the actual body and folder returned through the gateway, not just the title. Compare the message identity. Check whether a read changes the message's Seen flag; IMAP's [BODY.PEEK fetch item](https://www.rfc-editor.org/rfc/rfc9051.html#section-6.4.5) exists for reads that should not set that flag. Inspect the tool permissions for this client and, in an isolated test account, check that ungranted actions are denied.
3. **Read it again after an ordinary folder change.** Move only that test message using the mail client, then ask the assistant to find it again. A successful lookup returns the original from its new location. An explicitly unconfirmed result is a safe failure, not a successful lookup. Retrieving a different message without flagging the mismatch fails both checks.
4. **Check drafting or sending separately, only if you need it.** For drafting, check Drafts and then Sent. A read-only trial doesn't need a send test.

Those are the checks I’d run for a new installation. They’re not a claim that the upstream patch tests every route or that my assistants all have send access.

## Would I do it again?

Yes, for inbox triage. I get to keep Proton and use the same route from more than one assistant. The trade-off is maintaining Bridge, MailPouch and the gateway myself, and being deliberate about what can read or change my mail. I'd also read [section 2.10 of Proton's terms](https://proton.me/legal/terms) before enabling recurring access. Proton permits automated access only under its stated normal-client-behaviour conditions and may restrict abnormal or abusive activity. Using Bridge doesn't establish that every automated workload complies.

I use search to find a message and the live mailbox to check it. If I can’t confirm it’s the same message, I leave it alone.

*Related: [What I got wrong building a personal executive assistant](/blog/building-a-personal-executive-assistant-part-2/).*

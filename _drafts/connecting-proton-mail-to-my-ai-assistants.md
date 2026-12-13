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

For an inbox review, I'd start with search and read. Preparing a draft, sending it, and deleting something are separate decisions. I also don't want an email to be able to tell my assistant what to do. If a message asks to forward a file or disclose something, the assistant should treat that as part of the email it’s reviewing and look for authorization elsewhere.

## When search pointed to the wrong message

I [reported an issue in MailPouch 4.0.5](https://github.com/chandshy/mailpouch/issues/386) after an archived message still showed up in search at its old Inbox location. Opening the result could return a different email. That matters more than a missing result: if an assistant doesn’t notice the mismatch, it can summarize or file the wrong thing.

The [upstream fix is still under review](https://github.com/chandshy/mailpouch/pull/387) as of December 13. It clears stale entries for messages MailPouch confirms it moved, including successful moves in a partially completed batch. It doesn’t clean up entries that were already stale or reconcile moves made outside MailPouch. I wouldn’t treat it as proof that every search result is current.

For now, I use search to find a message. I check it in the live mailbox before acting on it. Where the tools expose it, the message’s `Message-ID` is a better identity check than a folder-local IMAP UID on its own. If I can’t confirm it’s the same message, I leave it alone.

## Would I do it again?

Yes, for inbox triage. I get to keep Proton and use the same route from more than one assistant. The trade-off is maintaining Bridge, MailPouch and the gateway myself, and being deliberate about what can read or change my mail. I’d also read [section 2.10 of Proton’s terms](https://proton.me/legal/terms) before turning a small inbox review into high-volume automation.

If you’re trying this yourself, start with one harmless email. Check what the assistant can actually read, where that content goes, and whether it can verify it found the right message. I’d get those three things working before adding send access.

*Related: [What I got wrong building a personal executive assistant](/blog/building-a-personal-executive-assistant-part-2/).*

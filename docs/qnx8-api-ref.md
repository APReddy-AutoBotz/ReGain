# QNX 8.0 host route and native evidence

**G0-A BLOCKED, 2026-11-28 IST.** The owner reports deploying the noncommercial SDP 8.0 license. The installed Ubuntu Software Center lists the SDP 8.0 baseline as accessible. Its installed-package list was empty at this checkpoint. Local activation, compiler and guest execution remain unverified. [Initial inventory](../evidence/g0-a/result.md) · [Setup evidence](../evidence/g0-a/20261128-wsl-qemu/report.md)

## Getting to the first native run

1. In the authenticated QNX Software Center, verify access to SDP 8.0 (`com.qnx.qnx800`) and the QEMU quick-start image (`com.qnx.qnx800.quickstart.qemu`). Record only accessible or installed package IDs and versions. Redeployment of the owner's license is unnecessary unless QNX reports an entitlement problem. [Official QSC installer](https://www.qnx.com/download/feature.html?programid=79441) · [SDP installation guide](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.qnxsdp.quickstart/topic/install_host.html)
2. First local attempt uses Ubuntu 24.04.3 under WSL2 with x86-64 QEMU 8.2.2 and KVM. The regular user created an empty KVM VM after the approved group change. QEMU's QMP interface reported a running machine in both KVM and TCG modes. Software emulation remains a fallback if the licensed image encounters an accelerator-specific issue. QNX documents Ubuntu Desktop for its QEMU image. Actual QSTI boot under WSL2 remains a separate test. The Self-Hosted Developer Desktop is included in the QEMU QSTI and may help guest-side diagnosis after boot; G0-A still requires an actual host cross-build. [QSTI requirements](https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti_qemu/about.html) · [QSTI launch](https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti_qemu/getting_started.html) · [Developer Desktop](https://qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.qdd/topic/about.html)
3. For native feasibility on this Windows host, QNX documents generated x86-64 guests using VMware or VirtualBox. Either requires an available virtualization product and owner-approved installation or configuration. Use the SDK release's local setup script, then verify the installed image generator options from the initialized shell. The Windows host and QEMU are a different combination from the ones in QNX's support table. The hackathon submission instructions explicitly name hardware or QEMU. Confirm acceptance before relying on another VM for submission. [Supported combinations](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkqnximage.html) · [QNX SDP host requirements](https://developers.qnx.com/developers/docs/relnotes8.0/com.qnx.doc.release_notes/topic/8.0.6_prod_release_notes/8.0.6_rn.html) · [Competition rules](https://qnx.devpost.com/rules)

## Native verification queue

| Item | Local status | Evidence required |
|---|---|---|
| Target and compiler | NOT RUN | Guest uname, SDK release/package, exact installed x86-64 compiler variant, flags, executable and guest hello output |
| T01 request/reply and timeout | NOT RUN | Native MsgSend/MsgReceive/MsgReply, independent bounded wait, timeout result and guest monotonic elapsed time |
| T01 host replay | NOT RUN | Versioned golden observation over verified private transport, returned computed value and matching sequence, host RTT |
| Effective priorities | NOT RUN | Actual scheduling permissions, configured and effective values during IPC, inheritance behavior |
| T14 kernel trace probe | NOT RUN | Tracer presence, privilege and a short native trace or observed limitation |
| T03 integrated causality | NOT RUN | Approved QNX command and subsequent MuJoCo state |

First capture the guest identity and compile/deploy a native hello with the installed QNX 8 reference. Then test the channel API and timeout before using the golden fixture. The host token is opaque in the guest. Record target compute and host round-trip times using their respective monotonic clocks. [QNX ChannelCreate reference](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/channelcreate.html)

The [native process and IPC probe](../controller/qnx/ipc-smoke.md), [exact-fixture replay](../controller/qnx/replay.md) and [event-driven supervisor](../controller/qnx/supervisor_service.md) include build prerequisites and expected evidence. All three await a QNX compiler and guest execution. The supervisor also requires trusted native ingress, dispatch, policy processes and host response transport before integrated fault or causal tests.

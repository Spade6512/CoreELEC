# XS10.6_V3_PGSColourReselect1_Public1 release notes

A community XS10.6 derivative for the UGOOS AM6B, based on XS10.6_V3 for CoreELEC 21.3 Omega Amlogic-ng.arm. This normal update combines two project changes. The combined image underwent its own physical tests and a normal return to the original installation.

## Fixes

- Re-selecting the currently displayed PGS track preserves graphics that Kodi has already decoded and queued. In the early local-file case, the original V3 displayed 0 of 72 checked subtitle patches after the request. This build displayed 72 of 72. On a forward-only HTTP input that rejects nonzero range requests, the original displayed 0/4 pages after reselection and this build displayed 4/4. Genuine PGS-to-SRT and SRT-to-PGS changes still reopened the appropriate stream.
- Native HDR10 PGS colour correction is available through the normal subtitle preference subtitles.am6bhdr10pgsinterior, disabled by default. Embedded and external PGS were measured separately. Of 36 source colours, 19 moved closer to the authored same-frame digital video reference, 17 retained the same error and 0 moved farther away. Exact matches rose from 5 to 9. Matches with all three components within one code rose from 13 to 29. Switching correction back off restored all 36 values on both measured pages.
- The joint trial re-selected a visible PGS track while correction was active. Later captions remained visible and each of the two measured pages showed the expected 19 corrected colours.

## Regression coverage and scope

Fourteen physical routes covered the joint trial, two local reselection timings, forward-only HTTP, a genuine subtitle-track change, a colour-input-mode change, embedded and external PGS, text, automatic and forced-SDR modes, and three output guards. The TV-led Dolby Vision, low-latency Dolby Vision and native SDR guards compared 12,960 internal code components. Switching the source colour mode restored all 36 PQ patches. The source-mode control independently replayed the recorded seek requests against the same encoded movie with the original ARM demux library.

The colour result covers the recorded AM6B HDR10 digital tap and authored same-frame video. Both Dolby modes were tested for preservation. Optical panel measurements and measurements at the HDMI connector remain separate. The separate 5,729-colour comparison for three outputs was made on original XS10.6_V3. A slower reselect on a seekable file can recover its graphics on the original firmware.

## Installation and recovery

On a matching AM6B Amlogic-ng.arm installation, copy the complete update TAR into /storage/.update/ and reboot normally. This build was installed from XS10.6_V3 and reverted with the original TAR below through the normal updater. The household Kodi instance returned to its home screen. The queue fix is active in the updated player. The separate native HDR10 preference can be enabled in subtitle settings.

| File or component | Verified value |
|---|---|
| Normal update | `CoreELEC-Amlogic-ng.arm-21.3-Omega_forbxy_XS10.6_V3_PGSColourReselect1_Public1.tar` |
| File size | `350,976,000 bytes` |
| Update SHA-256 | `9098225c611069849b5be19efb7e86c9cb6430650fcacc41061bd67451b29103` |
| Kernel SHA-256 | `04dc60477741f2a78736d28b1bc7181e94b505997091657f47ba3dfc9c2a40a6` |
| SYSTEM SHA-256 | `b16e521cf334de25111f984c998b4ed70f267bc8b4c955236545f7967d4f8e41` |
| Kodi SHA-256 | `3d51e9f47cf1f68f0af6724ff2f9c25ba136d6f905ffe30d5b4864628d990035` |
| Verified recovery update | `CoreELEC-Amlogic-ng.arm-21.3-Omega_forbxy_XS10.6_V3.tar` |
| Recovery update SHA-256 | `69685a4772c3b470eaae2380a13a6bd70124e87e25534986fdcdeca398167833` |

The accompanying CSV contains the measured subtitle and authored video values, setting states and signed differences from each of the three positive combined-image trials. The table includes the complete SHA-256 values for download verification. CoreELEC and XS10.6 are the upstream foundations. The fixes and verification described here are this project's work.

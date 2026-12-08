# CoreELEC XS10.6 for UGOOS AM6B

面向 UGOOS AM6B 的独立社区项目，基于 CoreELEC 21.3 Omega 和 bxy007 的 X10.6，集成项目自身的字幕、播放和显示修改，以及单独标注来源的 P3i T5 杜比视界选项。

This independent community project develops and tests CoreELEC changes for the UGOOS AM6B. It builds on CoreELEC 21.3 Omega and bxy007’s X10.6 work. Adapted P3i T5 options are identified separately from the original X10.6 settings and this project’s own changes.

## 稳定版发行 / Stable releases

当一个或多个具体问题得到修复，并在 UGOOS AM6B 上用同一触发条件复测通过后，本项目发布经实机验证、可安装使用的稳定版。发行说明列出已修复问题、验证条件与结果、相关回归、仍影响使用的已知问题，以及安装、升级、回退步骤和文件校验值。源码重建和字幕色卡测试属于开发工作。

A stable release includes installable firmware. For each fix, the release notes identify the original symptom, the conditions used to reproduce it, and the results on the UGOOS AM6B with the release build. They also document regression coverage, known issues, installation, upgrade and rollback instructions, and file checksums.

## XS10.6_V3 开发状态 / Development status

XS10.6_V3 是当前字幕测试采用的 AM6B 参考版本。测试覆盖原生 HDR10、电视主导 Dolby Vision 和播放器主导 Dolby Vision（LLDV）。半透明字幕及标准 Dolby Vision 的黑位差异仍在排查。公开安装包尚待稳定版验收。

XS10.6_V3 is the AM6B reference build for subtitle testing. Current investigations cover translucent subtitles and a black-level difference on the display-led Dolby Vision path. Public firmware qualification is pending.

[稳定版 / Releases](https://github.com/Spade6512/CoreELEC/releases) · [CoreELEC](https://github.com/CoreELEC/CoreELEC) · [bxy007](https://github.com/bxy007) · [P3i T5](https://github.com/pannal/CoreELEC/releases/tag/T5)

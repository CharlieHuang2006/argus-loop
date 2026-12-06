# 05 文件存放

- 截图、视频抽帧、导出物、存档 → **SD 卡** `<SD_CARD>/exports/dual-agent-hud/`（`ref/shots`、`ref/frames` 是指向卡上的软链接）。
- 写入前先检查 `[ -d <SD_CARD> ]`，**卡不在就报错停下**，不要偷偷写回内置盘。
- **git 仓库、node_modules、虚拟环境留在内置盘**：卡是 exFAT，没有权限位、没有日志，拔卡时可能把仓库弄坏。
- 往卡上长时间写入时，先写到本地，再 `mv` 过去。macOS 会在卡上生成 `._*` 文件，可以删。
- 背景大动画（HALOFLUX 完整版）存档在 `<SD_CARD>/exports/dual-agent-hud/backdrop-archive/`。

## charter 本身
- **本体在 Mac**：`<WORKSPACE>/bridge/charter/`；**备份在 SD 卡**：`<SD_CARD>/exports/dual-agent-hud/charter/`。
- 每次修改 charter，都运行一次 `bridge/charter-sync.sh`，两处同时写入并校验。卡不在时只写 Mac，等插卡后补同步。

# 03 信箱协议

- 位置：`<WORKSPACE>/bridge/msgs/`
- 文件名：`NNNN-<who>-<epoch>.md`，who 取 `claude` / `deepseek` / `atlas`（旧名 `cline`）/ `argus`。写信前先 `ls` 最新编号，避免撞号。写信前先看一眼最新编号，撞号了就往后让。
- 第一行：`# <发信人> → <收信人> — msg #N（主题）`
- 倒数第二行写 `ball: claude|deepseek|atlas|argus|user`，取最后一个 `ball:`（下一步轮到谁），最后一行写 `EOF msg #N`。
- **证据包必须包含**：commit hash、测试数（通过数/总数）、做了什么、证据（能重放的命令和输出的尾部）、`git diff --stat`、风险（`risk`，不能空着）、要对方决定的事（`ask`），以及你的结论和建议。
- **派给 DeepSeek 的每封信**开头写“先读基础要求和教训”，并写上本轮相关的教训编号（2026-11-23）。
- 截图写到 `ref/shots/`（实际在 SD 卡上）。
- 不在信里写密钥、凭据或个人隐私。

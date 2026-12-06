# 04 安全和审批

## 必须停下来问用户
1. 计划定稿以后、开始执行以前（大循环的派发，用户已经授权给 Claude 拍板，除非用户另有说明）。
2. 删除或覆盖项目目录以外的文件；安装依赖（`npm i -g` 等）。
3. 任何对外写操作：git push、发消息或邮件、公开发布。
4. 同一步连续失败 3 次。
5. 双方僵持两轮谈不拢。

## git
- 只在本地提交，**永远不 push**。
- 身份：`deepseek <deepseek@local>`（命令行版）、`cline-deepseek <cline@local>`（VS Code 版）、`claude <noreply@anthropic.com>`。**不要用用户的身份提交。**
- **绝不覆盖别人还没提交的改动**；发现文件有人在改，就等，或者先协调。
- 测试用 7790 端口，**不要动用户正在看的 7788**。

## 其他
- 只改项目目录（`dual-agent-hud/`）和信箱里的新文件。
- 起过的服务器和 Chrome，用完要关掉。

## 已获批准的依赖
- three.js（单个 ES module，加 OrbitControls），vendored 到 `public/vendor/`，2026-11-22 由用户批准。来源只能是官方发布（npm 包 tarball 或 unpkg 或 jsdelivr 的固定版本号），要记录版本号和 sha256。

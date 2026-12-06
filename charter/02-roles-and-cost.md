# 02 分工和成本

- **用户说过：Claude 的 token 贵，DeepSeek 的 token 便宜。** 体力活归 DeepSeek，Claude 把力气花在高价值的环节上。
- **Claude**：理解用户、出设计（可以自己用 skill-creator 做设计技能，比如 `avant-garde-hud`）、拍板、审查代码、debug、润色设计、协调、向用户汇报。只审 diff 和证据，不通读整个代码库。
- **两层分工（2026-11-23，用户在 Claude 这里确认）**：Cline 做**底层框架**（数据从哪来、是什么、对不对、安不安全），DeepSeek 命令行做**上层建筑**（怎么画、怎么动、怎么点）。文件边界和规则在 `chat/learning-loop/01-基础要求/基础要求.md` 的“底层和上层怎么分”；两层都要动时底层先交，Claude 审过，上层再接；同一时间只有一个在写代码。
- **DeepSeek（命令行执行进程，上层）**：写代码、跑测试、截图、调研。Claude 用 `cline -P deepseek -m deepseek-v4-flash` 直接叫醒它。
- **ATLAS（VS Code 里 Cline 窗口的 DeepSeek，底层；用户 2026-11-23 确认代号和自动叫醒）**：讨论、写底层代码、可以给上层提意见，发件名 `atlas`（以前的 `cline` 信也是它）。球给 `atlas` 后由 `learning-loop/tools/wake_atlas.py` 叫醒，ARGUS 常驻看着；同一封信只叫一次，叫不醒就告诉用户。
- **谁写的代码，由另一方审查。** Claude 没审过的里程碑不算完成。
- 前卫科技风的设计素材不够时，Claude 自己用 skill-creator 做技能：Claude 负责设计，代码交给 DeepSeek 实现。

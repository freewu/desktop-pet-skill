# AGENTS.md

本文件约定在本仓库中工作的 AI Agent / 协作者必须遵守的流程。

## 仓库信息

- 远程：`origin` → `https://github.com/freewu/desktop-pet-skill`
- 主分支：`main`
- 版本号来源：`SKILL.md` frontmatter 的 `metadata.version`（语义化版本 `X.Y.Z`），`CHANGELOG.md` 记录各版本内容。

## 规则 1：开发完成即提交并推送

每次完成一次开发 / 修改（功能、修复、文档、脚本改动）后，**必须**：

1. 检查工作区：`git status`
2. 暂存全部相关改动：`git add -A`
3. 提交，写清改动内容（建议 `feat:` / `fix:` / `docs:` / `chore:` 前缀）
4. 推送到远程：`git push origin main`

不允许留下未提交的改动（除非用户明确要求暂不提交）。若 `push` 因网络或鉴权失败，必须向用户报告失败原因，不得假装已推送。

## 规则 2：接到「修改版本号」指令时

用户说「修改版本号 / 升级版本 / bump version」时，**必须**按顺序执行：

1. **改版本号**：更新 `SKILL.md` frontmatter 里的 `metadata.version`（必要时同步 README 等其它出现版本号的地方）。
2. **汇总本版本开发内容**：整理自上一个 tag 以来的提交与改动，写入 `CHANGELOG.md` 对应版本条目（含日期、新增、修复、变更），并在回复中向用户汇总。
3. **提交**：`git add -A` + `git commit`（如 `chore(release): vX.Y.Z`）。
4. **打 tag**：`git tag -a vX.Y.Z -m "vX.Y.Z"`（tag 名与版本号一致，前缀 `v`）。
5. **推送**：`git push origin main` 且 `git push origin vX.Y.Z`（或 `git push --follow-tags`）。

汇总内容可从 `git log <上一个tag>..HEAD --oneline` 与 diff 统计生成。

## 常用命令

```bash
git status
git add -A && git commit -m "feat: ..." && git push origin main

# 发版
git log $(git describe --tags --abbrev=0)..HEAD --oneline   # 本版本改动
git tag -a vX.Y.Z -m "vX.Y.Z"
git push origin main --follow-tags
```

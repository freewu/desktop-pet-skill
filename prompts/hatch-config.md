---
description: 配置 hatch-pet 图像后端（provider / model / access_key），或 show / test / clear
argument-hint: "[show | test [--live] | clear | provider=... model=... access_key=...]"
---
用户执行了 `/hatch-config` 斜杠指令。

请直接用 bash 运行下一条命令（参数原样传递，不要改写 access_key，不要把完整 key 写进回复；若参数值含空格或 shell 特殊字符，用单引号包裹该参数）：

```bash
python ~/.pi/agent/skills/hatch-pet/scripts/hatch_config.py ${@:-show}
```

规则：
- 未传参数或参数为 `show` 时（下方已默认展开为 `show`）：汇报当前生效配置（脚本已对 key 脱敏）及配置来源/路径。
- 含 `provider=` / `model=` / `access_key=`（或 `--provider` / `--model` / `--access-key`）时：脚本会写入 `~/.hatch-pet/image-config.json`；把脚本返回的 JSON 用中文摘要（provider、base_url、model、edit_model、脱敏后的 access_key、配置路径）。若同时带 `test`，脚本会先保存配置再探测。
- `test` 只做鉴权探测，不出图、不计费；`test --live` 会真实生成 1 张测试图（会计费，openai/aliyun 1024×1024、volcengine 与 wan2.5/2.6 1280×1280），仅在用户明确要求时才运行。
- 如果脚本报用法错误，或参数是明显占位符（如 `<ARK_KEY>`、`你的KEY`），给出正确用法示例：
  - `/hatch-config provider=volcengine model=doubao-seedream-4-0-250828 access_key=<ARK_KEY>`
  - `/hatch-config provider=openai model=gpt-image-2 access_key=<KEY> base_url=https://host/v1`
  - `/hatch-config provider=aliyun model=qwen-image-3.0 access_key=<DASHSCOPE_API_KEY>`（千问 Qwen-Image；万象用 `model=wan2.7-image` / `wan2.6-t2i` / `wan2.5-t2i-preview` 等，也可写 `model=qwen` 或 `model=wan`）
  - `/hatch-config test` / `/hatch-config test --live` / `/hatch-config clear`
- 安全：绝不在回复、日志或命令中回显完整 `access_key`；命令出错时只转述错误要点并给出下一步建议。

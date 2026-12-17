# QQ 表情回应

AstrBot 插件，通过 QQ 个人号 OneBot v11（`aiocqhttp`）适配器给 QQ 群消息贴表情。依赖 NapCat 的 `set_msg_emoji_like` 接口，详见 [NapCat API 文档](https://napneko.pages.dev/develop/api/doc)。

## 用法

在 QQ 群里用同一条消息 @ 机器人并输入指令。

| 场景 | 操作 | 结果 |
| --- | --- | --- |
| 给指令消息贴表情 | @ 机器人并输入 `/react ㊗️` | 给这条指令消息贴上 ㊗️ |
| 给之前的消息贴表情 | 引用那条消息，@ 机器人并输入 `/react 🍬` | 给被引用的消息贴上 🍬 |
| 一次贴多个表情 | @ 机器人并输入 `/react 😂👍😂` 或 `/react 😂 👍 😂` | 各贴一个 😂 和 👍 |

支持 QQ 内置小表情和 QQ 接受的单码点 Unicode Emoji（如 😂、👍、❤️）。国旗、肤色变体等多码点表情会跳过。贴失败时，回复会列出失败的表情，例如 `😂㊗️暂不支持贴表情`。

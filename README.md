# QQ 表情回应

AstrBot 插件，通过 QQ 个人号 OneBot v11（`aiocqhttp`）适配器给 QQ 群消息贴表情。依赖 NapCat 的 `set_msg_emoji_like` 接口，详见 [NapCat API 文档](https://napneko.pages.dev/develop/api/doc)。

在群里实际 @ 机器人，再发送 `/react 😂👍😂`，机器人会给这条指令消息各贴一个 😂 和 👍。要给之前的消息贴表情，先引用那条消息，再用同样的指令。

表情之间可以有空格，也可以连写。支持 QQ 内置小表情和 QQ 接受的单码点 Unicode Emoji（如 😂、👍、❤️）。国旗、肤色变体等多码点表情会跳过。

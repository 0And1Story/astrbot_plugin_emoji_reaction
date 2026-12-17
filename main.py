from aiocqhttp.exceptions import Error as OneBotError
from emoji import analyze

from astrbot.api import logger
from astrbot.api.event import filter
from astrbot.api.message_components import At, Face, Plain, Reply
from astrbot.api.star import Star
from astrbot.core.platform.sources.aiocqhttp.aiocqhttp_message_event import (
    AiocqhttpMessageEvent,
)


class EmojiReaction(Star):
    @filter.platform_adapter_type(filter.PlatformAdapterType.AIOCQHTTP)
    @filter.event_message_type(filter.EventMessageType.GROUP_MESSAGE)
    async def on_react(self, event: AiocqhttpMessageEvent) -> None:
        """处理 QQ 群里的 @机器人 /react 指令。"""
        messages = event.get_messages()
        bot_id = event.get_self_id()
        if not any(isinstance(part, At) and str(part.qq) == bot_id for part in messages):
            return

        # QQ 引用消息时可能附带一段 @ 原作者，直接从文本段读取指令。
        text = " ".join(part.text for part in messages if isinstance(part, Plain))
        words = text.split(maxsplit=1)
        if not words or words[0] != "/react":
            return
        event.stop_event()

        reactions: dict[str, Face | Plain] = {
            str(part.id): part for part in messages if isinstance(part, Face)
        }
        if len(words) == 2:
            for token in analyze(words[1]):
                char = token.chars.rstrip("\ufe0f")
                # Unicode 表情使用十进制码点，短 ID 会落入 QQ 内置表情的范围。
                if len(char) == 1 and ord(char) >= 1000:
                    reactions.setdefault(str(ord(char)), Plain(token.chars))
        if not reactions:
            await event.send(event.plain_result("用法：/react 😂"))
            return

        message_id = next(
            (part.id for part in messages if isinstance(part, Reply)),
            event.message_obj.message_id,
        )
        target_id = int(message_id)
        failed: list[Face | Plain] = []
        for emoji_id, part in reactions.items():
            try:
                result = await event.bot.call_action(
                    "set_msg_emoji_like",
                    self_id=bot_id,
                    message_id=target_id,
                    emoji_id=emoji_id,
                    set=True,
                )
            except OneBotError as exc:
                logger.warning("QQ 表情回应失败，表情 ID %s：%s", emoji_id, exc)
            else:
                if not isinstance(result, dict) or result.get("result") is not False:
                    continue
                logger.warning("QQ 拒绝了表情回应，表情 ID %s", emoji_id)
            failed.append(part)

        if failed:
            await event.send(event.chain_result([*failed, Plain("暂不支持贴表情")]))

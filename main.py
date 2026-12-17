from aiocqhttp.exceptions import Error as OneBotError
from emoji import analyze

from astrbot.api import logger
from astrbot.api.event import filter
from astrbot.api.message_components import At, BaseMessageComponent, Face, Plain, Reply
from astrbot.api.star import Star
from astrbot.core.platform.sources.aiocqhttp.aiocqhttp_message_event import (
    AiocqhttpMessageEvent,
)


def _collect_reactions(
    parts: list[BaseMessageComponent], *, accept_ids: bool
) -> dict[str, Face | Plain]:
    reactions: dict[str, Face | Plain] = {}
    for part in parts:
        if isinstance(part, Face):
            reactions.setdefault(str(part.id), part)
            continue
        if not isinstance(part, Plain):
            continue

        for word in part.text.split():
            if accept_ids and word.isascii() and word.isdecimal():
                emoji_id = word.lstrip("0") or "0"
                reactions.setdefault(emoji_id, Plain(f"[{emoji_id}]"))
                continue

            for token in analyze(word):
                char = token.chars.rstrip("\ufe0f")
                # Unicode 表情使用十进制码点，短 ID 会落入 QQ 内置表情的范围。
                if len(char) == 1 and ord(char) >= 1000:
                    reactions.setdefault(str(ord(char)), Plain(token.chars))
    return reactions


class EmojiReaction(Star):
    @filter.platform_adapter_type(filter.PlatformAdapterType.AIOCQHTTP)
    @filter.event_message_type(filter.EventMessageType.GROUP_MESSAGE)
    async def on_react(self, event: AiocqhttpMessageEvent) -> None:
        """处理 QQ 群里的 /react 和 /emojiid 指令。"""
        messages = event.get_messages()
        bot_id = event.get_self_id()
        if not any(isinstance(part, At) and str(part.qq) == bot_id for part in messages):
            return

        # QQ 引用消息时可能附带一段 @ 原作者，直接从文本段读取指令。
        for index, part in enumerate(messages):
            if isinstance(part, Plain) and (words := part.text.split(maxsplit=1)):
                break
        else:
            return

        command = words[0]
        if command not in ("/react", "/emojiid"):
            return
        event.stop_event()

        arguments: list[BaseMessageComponent] = [
            part
            for part in messages[index + 1 :]
            if isinstance(part, Face) or (isinstance(part, Plain) and part.text.strip())
        ]
        if len(words) == 2:
            arguments.insert(0, Plain(words[1]))

        reply = next((part for part in messages if isinstance(part, Reply)), None)
        lookup_ids = command == "/emojiid"
        react_from_reply = not lookup_ids and not arguments and reply is not None
        if reply is not None and (lookup_ids or react_from_reply):
            arguments.extend(reply.chain or [])

        reactions = _collect_reactions(
            arguments, accept_ids=not lookup_ids and not react_from_reply
        )
        if not reactions:
            message = (
                "没有找到可识别的表情。"
                if lookup_ids or react_from_reply
                else "用法：/react 😂"
            )
            await event.send(event.plain_result(message))
            return

        if lookup_ids:
            rows: list[BaseMessageComponent] = []
            for row, (emoji_id, part) in enumerate(reactions.items(), start=1):
                line_end = "\n" if row < len(reactions) else ""
                rows.extend((part, Plain(f": {emoji_id}{line_end}")))
            await event.send(event.chain_result(rows))
            return

        message_id = reply.id if reply is not None else event.message_obj.message_id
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

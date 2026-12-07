"""Адаптеры мессенджеров: общий интерфейс + Telegram/WhatsApp/MAX.

WhatsApp и MAX — эмуляторы с тем же интерфейсом: в месте подключения
реального API достаточно переопределить send_message и реализовать
поллинг входящих сообщений.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Callable


@dataclass
class IncomingMessage:
    messenger: str          # telegram | whatsapp | max
    messenger_id: str       # id отправителя в мессенджере
    text: str
    user_name: str = ""


@dataclass
class OutgoingMessage:
    messenger_id: str
    text: str
    messenger: str = "telegram"


class BaseMessengerAdapter(ABC):
    """Общий интерфейс адаптера мессенджера."""

    messenger: str = "base"

    @abstractmethod
    async def send_message(self, msg: OutgoingMessage) -> None:
        """Отправить сообщение пользователю."""

    async def handle_message(self, incoming: IncomingMessage,
                             handler: Callable[[IncomingMessage], str]) -> None:
        """Получить ответ ассистента и отправить его обратно."""
        reply = await handler(incoming)
        await self.send_message(OutgoingMessage(
            messenger_id=incoming.messenger_id,
            text=reply,
            messenger=self.messenger,
        ))


class TelegramAdapter(BaseMessengerAdapter):
    """Реальный адаптер Telegram (aiogram), см. telegram_bot/bot.py."""

    messenger = "telegram"

    def __init__(self, bot) -> None:
        self._bot = bot

    async def send_message(self, msg: OutgoingMessage) -> None:
        await self._bot.send_message(chat_id=int(msg.messenger_id), text=msg.text)


class WhatsAppAdapter(BaseMessengerAdapter):
    """Эмулятор WhatsApp.

    Для подключения реального API замените _deliver на вызов
    WhatsApp Business API (Meta) — send в endpoint /{phone_number_id}/messages.
    Входящие сообщения принимает webhook; здесь оставлен метод emulate_incoming
    для тестирования без API.
    """

    messenger = "whatsapp"

    def __init__(self) -> None:
        self.sent: list[OutgoingMessage] = []

    async def send_message(self, msg: OutgoingMessage) -> None:
        self.sent.append(msg)  # заглушка доставки

    async def emulate_incoming(self, phone: str, text: str,
                               handler: Callable[[IncomingMessage], str],
                               user_name: str = "") -> str:
        """Имитация входящего сообщения (для тестов и локального прогона)."""
        incoming = IncomingMessage("whatsapp", phone, text, user_name)
        await self.handle_message(incoming, handler)
        return self.sent[-1].text


class MaxAdapter(BaseMessengerAdapter):
    """Эмулятор мессенджера MAX (VK).

    Для продакшена: реализуйте получение обновлений через Bot API MAX
    (long poll / callback) и отправку через POST /messages с токеном бота.
    """

    messenger = "max"

    def __init__(self) -> None:
        self.sent: list[OutgoingMessage] = []

    async def send_message(self, msg: OutgoingMessage) -> None:
        self.sent.append(msg)  # заглушка доставки

    async def emulate_incoming(self, user_id: str, text: str,
                               handler: Callable[[IncomingMessage], str],
                               user_name: str = "") -> str:
        incoming = IncomingMessage("max", user_id, text, user_name)
        await self.handle_message(incoming, handler)
        return self.sent[-1].text

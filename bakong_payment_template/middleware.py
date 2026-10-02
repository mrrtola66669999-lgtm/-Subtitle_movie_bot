from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from typing import Callable, Dict, Any, Awaitable
from bakong_payment_template.db import get_user, add_user

def get_paywall_keyboard() -> InlineKeyboardMarkup:
    """Generates the purchase button keyboard."""
    keyboard = [
        [InlineKeyboardButton(text="💎 ទិញគម្រោង Premium ($5)", callback_data="buy_premium")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

class AccessControlMiddleware(BaseMiddleware):
    """
    aiogram v3 Middleware to block non-premium users.
    Bypasses:
    - /start command
    - Payment callback queries (buy_premium, verify_payment, cancel_payment)
    """
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        user_id = None
        is_callback = False
        bypass = False
        
        # 1. Determine event type and check for bypass
        if isinstance(event, Message):
            user_id = event.from_user.id
            # Bypass /start command
            if event.text and event.text.startswith("/start"):
                bypass = True
                
        elif isinstance(event, CallbackQuery):
            user_id = event.from_user.id
            is_callback = True
            # Bypass payment commands callback queries
            if event.data in ["buy_premium", "cancel_payment"] or event.data.startswith("verify_payment:"):
                bypass = True

        if user_id is None:
            return await handler(event, data)

        # 2. Make sure user exists in our local DB
        user = get_user(user_id)
        if not user:
            add_user(user_id)
            user = get_user(user_id)

        # 3. Check Premium Status
        if user and user["is_premium"]:
            # User is premium, allow request to proceed
            return await handler(event, data)
            
        # 4. Handle non-premium users
        if bypass:
            return await handler(event, data)
            
        if is_callback:
            # Answer callback query to show popup notification
            await event.answer("⚠️ សូមទិញគម្រោង Premium ជាមុនសិនដើម្បីប្រើប្រាស់ប៊ូតុងនេះ!", show_alert=True)
        else:
            # Send message with paywall purchase button
            await event.answer(
                "⚠️ **សូមទិញគម្រោង Premium ដើម្បីបន្តការប្រើប្រាស់!**\n\n"
                "មុខងារនេះត្រូវបានចាក់សោសម្រាប់តែ Premium Member ប៉ុណ្ណោះ។ "
                "សូមចុចប៊ូតុងខាងក្រោមដើម្បីទូទាត់ប្រាក់ទិញគម្រោង Premium ក្នុងតម្លៃត្រឹមតែ **$5/រហូត**៖",
                reply_markup=get_paywall_keyboard(),
                parse_mode="Markdown"
            )
            
        return # Block execution (do not call handler)

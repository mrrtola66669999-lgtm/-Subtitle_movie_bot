import logging
import random
import string
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.filters import Command

# Import project files
from bakong_payment_template.config import BOT_TOKEN, PREMIUM_PRICE_USD
from bakong_payment_template.db import init_db, get_user, deactivate_user_premium
from bakong_payment_template.middleware import AccessControlMiddleware, get_paywall_keyboard
from bakong_payment_template.payment import (
    start_payment_polling, 
    cancel_active_payment, 
    trigger_manual_check
)

# Enable Logging
logging.basicConfig(level=logging.INFO)

# Initialize Bot and Dispatcher
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Register the access control middleware
dp.update.outer_middleware(AccessControlMiddleware())

def generate_txn_id() -> str:
    """Generates a random unique transaction ID."""
    chars = string.ascii_uppercase + string.digits
    return "TXN" + "".join(random.choices(chars, k=10))

def get_payment_keyboard(txn_id: str) -> InlineKeyboardMarkup:
    """Generates verification and cancellation buttons for checkout screen."""
    keyboard = [
        [
            InlineKeyboardButton(text="✅ ផ្ទៀងផ្ទាត់ (Verify)", callback_data=f"verify_payment:{txn_id}"),
            InlineKeyboardButton(text="❌ បោះបង់ (Cancel)", callback_data="cancel_payment")
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

@dp.message(Command("start"))
async def cmd_start(message: Message):
    """Greets the user and shows their premium status."""
    user_id = message.from_user.id
    user = get_user(user_id)
    
    status_text = "💎 **Premium Member**" if user and user["is_premium"] else "❌ **Normal User** (មិនទាន់មាន Premium)"
    
    welcome_msg = (
        f"👋 សួស្តី **{message.from_user.full_name}**!\n\n"
        "សូមស្វាគមន៍មកកាន់ Demo Bot សម្រាប់សាកល្បងបង់ប្រាក់ស្វ័យប្រវត្តិតាម KHQR (Bakong)។\n\n"
        f"📋 ស្ថានភាពគណនីបច្ចុប្បន្ន៖ {status_text}\n\n"
        "👉 សូមប្រើប្រាស់ Command /test ដើម្បីសាកល្បងមុខងារទូទៅរបស់ Bot (ដែលត្រូវបានចាក់សោសម្រាប់តែ Premium តែប៉ុណ្ណោះ)។"
    )
    
    # Show buy button if they are not premium yet
    if not user or not user["is_premium"]:
        await message.answer(welcome_msg, reply_markup=get_paywall_keyboard(), parse_mode="Markdown")
    else:
        # Show an option to reset premium for testing purposes
        reset_keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Reset Status ទៅជា Normal វិញ (សម្រាប់តេស្ត)", callback_data="reset_test_status")]
        ])
        await message.answer(welcome_msg, reply_markup=reset_keyboard, parse_mode="Markdown")

@dp.message(Command("test"))
async def cmd_test(message: Message):
    """A premium-only command to verify access control middleware is working."""
    await message.answer("🎉 **អបអរសាទរ!**\n\nលោកអ្នកអាចចូលប្រើប្រាស់មុខងារ Premium នេះបានដោយសារគណនីរបស់អ្នកមាន premium status ជោគជ័យ។")

@dp.callback_query(F.data == "buy_premium")
async def cb_buy_premium(callback: CallbackQuery):
    """Triggers the KHQR checkout and launches the background smart polling task."""
    user_id = callback.from_user.id
    txn_id = generate_txn_id()
    
    # In production, you would generate a real KHQR string or deep link calling NBC Bakong SDK
    # Example mock KHQR payload string:
    mock_khqr_payload = f"https://api.bakong.khqr.mock/pay?txn={txn_id}&amount={PREMIUM_PRICE_USD}"
    
    # We display a text representing the QR and ask the user to pay.
    # In production, you can use your bot to generate and send a real QR code image.
    checkout_text = (
        "💳 **ការទូទាត់ប្រាក់ទិញគម្រោង Premium**\n\n"
        f"💵 តម្លៃ៖ **${PREMIUM_PRICE_USD} USD**\n"
        f"🆔 លេខប្រតិបត្តិការ (Txn ID)៖ `{txn_id}`\n\n"
        "👇 សូមស្កេនរូបភាព QR ខាងក្រោមដើម្បីបង់ប្រាក់៖\n\n"
        "```\n"
        "   ┌─────────────────────────┐\n"
        "   │                         │\n"
        "   │    [ រូបភាព KHQR Code ]  │\n"
        "   │                         │\n"
        "   └─────────────────────────┘\n"
        "```\n"
        "💡 _ប្រព័ន្ធនឹងធ្វើការផ្ទៀងផ្ទាត់ដោយស្វ័យប្រវត្ត។ "
        "បន្ទាប់ពីបង់ប្រាក់រួច លោកអ្នកអាចរង់ចាំ ឬចុចប៊ូតុង 'ផ្ទៀងផ្ទាត់' ដើម្បីឆែកភ្លាមៗ។_"
    )
    
    # Send the checkout message
    checkout_msg = await callback.message.answer(
        text=checkout_text,
        reply_markup=get_payment_keyboard(txn_id),
        parse_mode="Markdown"
    )
    
    # Close original paywall message keyboard
    await callback.message.delete()
    
    # Start the async background polling task
    start_payment_polling(
        telegram_id=user_id,
        transaction_id=txn_id,
        message_id=checkout_msg.message_id,
        bot=bot
    )

@dp.callback_query(F.data.startswith("verify_payment:"))
async def cb_verify_payment(callback: CallbackQuery):
    """Handles manual verification button click."""
    user_id = callback.from_user.id
    txn_id = callback.data.split(":")[1]
    
    # Trigger manual check which will update the UI and skip the polling task's timer
    success = await trigger_manual_check(
        telegram_id=user_id,
        transaction_id=txn_id,
        message_id=callback.message.message_id,
        bot=bot
    )
    
    if success:
        # Check current active status
        user = get_user(user_id)
        if user and user["is_premium"]:
            await callback.answer("🎉 ការទូទាត់ប្រាក់ជោគជ័យ!")
        else:
            await callback.answer("⏳ ការទូទាត់កំពុងស្ថិតក្នុងស្ថានភាពរង់ចាំ (Pending)។ សូមរង់ចាំបន្តិច!", show_alert=True)
    else:
        await callback.answer("❌ មិនមានប្រតិបត្តិការសកម្មសម្រាប់ការទូទាត់នេះទេ។", show_alert=True)

@dp.callback_query(F.data == "cancel_payment")
async def cb_cancel_payment(callback: CallbackQuery):
    """Cancels payment check and updates UI."""
    user_id = callback.from_user.id
    
    # Cancel the background polling job
    cancel_active_payment(user_id)
    
    # Edit checkout message to show cancelled status
    await callback.message.edit_text(
        text="❌ **ការទូទាត់ប្រាក់ត្រូវបានបោះបង់!**\n\nលោកអ្នកបានចុចបោះបង់ការបង់ប្រាក់នេះ។ ប្រសិនបើចង់បង់ប្រាក់ម្តងទៀត សូមប្រើប្រាស់ Command /start ឡើងវិញបាទ។"
    )
    await callback.answer("ការទូទាត់ត្រូវបានបោះបង់!")

@dp.callback_query(F.data == "reset_test_status")
async def cb_reset_status(callback: CallbackQuery):
    """Reset premium status back to normal for testing purposes."""
    user_id = callback.from_user.id
    deactivate_user_premium(user_id)
    await callback.answer("🔄 បាន Reset គណនីទៅជា Normal វិញរួចរាល់!", show_alert=True)
    # Refresh start message
    await callback.message.delete()
    # Call cmd_start manually by rebuilding a mock Message object
    await cmd_start(callback.message)

async def main():
    # Initialize SQLite Database
    init_db()
    print("Database initialized successfully.")
    
    # Start bot polling
    print("Bot is starting...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())

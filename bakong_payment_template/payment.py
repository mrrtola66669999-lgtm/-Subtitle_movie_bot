import time
import asyncio
import aiohttp
from typing import Dict, Any
from aiogram import Bot
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from bakong_payment_template.config import BAKONG_API_URL, BAKONG_API_KEY
from bakong_payment_template.db import activate_user_premium

# Global dictionary to track active payments
# Structure: { telegram_id: { "task": Task, "manual_event": Event, "cancelled": bool } }
active_payments: Dict[int, Dict[str, Any]] = {}

async def call_bakong_api(transaction_id: str) -> str:
    """
    Mock function simulating the Bakong check transaction API.
    In real integration, you would call NBC Bakong API.
    Returns: 'PENDING', 'SUCCESS', 'FAILED', 'EXPIRED'
    """
    # Simulate network call delay
    await asyncio.sleep(0.5)
    
    # MOCK BEHAVIOR:
    # Normally returns PENDING. You can test SUCCESS by triggering it manually or mocking.
    # In production, make a real POST/GET request to NBC Bakong endpoint.
    print(f"Calling Bakong API for transaction: {transaction_id}")
    return "PENDING"

async def check_payment_and_update(telegram_id: int, transaction_id: str, message_id: int, bot: Bot) -> str:
    """Calls Bakong API and updates the bot UI if status changes from PENDING."""
    status = await call_bakong_api(transaction_id)
    
    if status == "SUCCESS":
        # 1. Activate premium in DB
        activate_user_premium(telegram_id)
        
        # 2. Update Telegram UI (Remove QR code and buttons, show success message)
        try:
            await bot.edit_message_text(
                chat_id=telegram_id,
                message_id=message_id,
                text="🎉 **ការទូទាត់ប្រាក់ជោគជ័យ!**\n\nសូមអបអរសាទរ! គណនីរបស់អ្នកត្រូវបានដំឡើងជា **Premium User** រួចរាល់ហើយ។ លោកអ្នកអាចប្រើប្រាស់មុខងារ Bot ទាំងអស់បានដោយសេរី។",
                parse_mode="Markdown"
            )
        except Exception as e:
            print(f"Failed to edit message: {e}")
            
    elif status in ["FAILED", "EXPIRED"]:
        try:
            await bot.edit_message_text(
                chat_id=telegram_id,
                message_id=message_id,
                text=f"❌ **ការទូទាត់ប្រាក់បរាជ័យ!**\n\nស្ថានភាព៖ {status}\nសូមសាកល្បងម្តងទៀត ឬទាក់ទងមកកាន់ Support។"
            )
        except Exception as e:
            print(f"Failed to edit message: {e}")
            
    return status

async def payment_polling_task(telegram_id: int, transaction_id: str, message_id: int, bot: Bot):
    """
    Smart polling job with dynamic interval delays:
    - Minute 1: Poll every 15 seconds.
    - Minute 2-3: Poll every 30 seconds.
    - Minute 4-5: Poll every 60 seconds.
    - Timeout at 5 minutes (300 seconds).
    """
    start_time = time.time()
    user_pay = active_payments.get(telegram_id)
    if not user_pay:
        return
        
    manual_event = user_pay["manual_event"]
    
    print(f"Started payment polling task for user {telegram_id}, transaction: {transaction_id}")
    
    try:
        while True:
            # Calculate elapsed time
            elapsed = time.time() - start_time
            if elapsed >= 300: # 5 minutes timeout
                print(f"Payment polling timed out for user {telegram_id}")
                try:
                    await bot.edit_message_text(
                        chat_id=telegram_id,
                        message_id=message_id,
                        text="⏰ **ការទូទាត់ប្រាក់បានហួសពេល (Timeout)!**\n\nការទូទាត់ប្រឡងត្រូវបានលុបចោលដោយសារហួសកំណត់ ៥ នាទី។ សូមចុចទិញគម្រោងម្តងទៀត ប្រសិនបើចង់ទូទាត់ប្រាក់។"
                    )
                except Exception as e:
                    print(f"Failed to edit message: {e}")
                break
                
            # Determine interval based on minutes elapsed
            if elapsed < 60:
                interval = 15
            elif elapsed < 180: # 1 to 3 minutes
                interval = 30
            else: # 3 to 5 minutes
                interval = 60
                
            # 1. Run check
            status = await check_payment_and_update(telegram_id, transaction_id, message_id, bot)
            if status in ["SUCCESS", "FAILED", "EXPIRED"]:
                break # Stop polling
                
            # 2. Wait for next interval or manual trigger (Verify button click)
            print(f"User {telegram_id} polling sleeping for {interval}s (elapsed: {int(elapsed)}s)...")
            try:
                # wait_for event.wait() will block until manual_event.set() is called
                # or until timeout (interval seconds) is reached.
                await asyncio.wait_for(manual_event.wait(), timeout=interval)
                
                # If we get here, manual_event.set() was called (Verify clicked)
                manual_event.clear() # Reset event
                print(f"Manual verify triggered for user {telegram_id}. Skipping interval timer to run check immediately.")
            except asyncio.TimeoutError:
                # Timeout reached naturally, continue to next loop iteration
                pass
                
    except asyncio.CancelledError:
        print(f"Payment polling task cancelled for user {telegram_id}")
    finally:
        # Cleanup global state
        if telegram_id in active_payments:
            del active_payments[telegram_id]

def start_payment_polling(telegram_id: int, transaction_id: str, message_id: int, bot: Bot):
    """Launches the payment polling job in the background."""
    # Cancel any existing active payment task for this user first
    cancel_active_payment(telegram_id)
    
    manual_event = asyncio.Event()
    loop = asyncio.get_event_loop()
    task = loop.create_task(payment_polling_task(telegram_id, transaction_id, message_id, bot))
    
    active_payments[telegram_id] = {
        "task": task,
        "manual_event": manual_event,
        "cancelled": False
    }

def cancel_active_payment(telegram_id: int):
    """Cancels any background polling tasks for the user (e.g. on Cancel button)."""
    if telegram_id in active_payments:
        task = active_payments[telegram_id]["task"]
        task.cancel()
        del active_payments[telegram_id]
        print(f"Cancelled active payment task for user {telegram_id}")

async def trigger_manual_check(telegram_id: int, transaction_id: str, message_id: int, bot: Bot) -> bool:
    """
    Called when the user clicks 'Verify' button.
    Forces an immediate check. If still pending, wakes up the sleeping background task
    so it skips the current timer and restarts its loop interval immediately.
    """
    if telegram_id not in active_payments:
        return False
        
    # Perform immediate check
    status = await check_payment_and_update(telegram_id, transaction_id, message_id, bot)
    
    # If still pending, trigger the event to wake up the background sleep immediately
    if status == "PENDING" and telegram_id in active_payments:
        active_payments[telegram_id]["manual_event"].set()
        
    return True

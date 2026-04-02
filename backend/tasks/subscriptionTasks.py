import asyncio
from services.emailService import sendSubscriptionExpiredEmail
from core.database import AsyncSessionLocal
from datetime import datetime, timezone
from tasks.celeryApp import celeryApp
from models.userModel import User
from models.planModel import Plan
from sqlalchemy import select
def runAsync(coro):
  try:
    loop = asyncio.get_event_loop()
    if loop.is_running():
      import concurrent.futures
      with concurrent.futures.ThreadPoolExecutor() as pool:
        future = pool.submit(asyncio.run, coro)
        return future.result()
    return loop.run_until_complete(coro)
  except RuntimeError:
    return asyncio.run(coro)
@celeryApp.task(name="tasks.subscriptionTasks.checkExpiredSubscriptions")
def checkExpiredSubscriptions():
  runAsync(checkExpiredSubscriptionsAsync())
async def checkExpiredSubscriptionsAsync():
  async with AsyncSessionLocal() as db:
    now = datetime.now(timezone.utc)
    defaultPlanResult = await db.execute(select(Plan).where(Plan.isDefault == True))
    defaultPlan = defaultPlanResult.scalars().first()
    if not defaultPlan:
       print("CRITICAL: No Default Subscription Plan Found In Database! Skipping Expiration Reversion!")
       return
    defaultPlanId = defaultPlan.planId
    defaultPlanName = defaultPlan.nameEn
    result = await db.execute(
      select(User).where(
        User.subscriptionExpiresAt != None,
        User.subscriptionExpiresAt < now,
        User.subscriptionPlan != defaultPlanId
      )
    )
    expiredUsers = result.scalars().all()
    for user in expiredUsers:
      oldPlanId = user.subscriptionPlan
      oldPlanResult = await db.execute(select(Plan).where(Plan.planId == oldPlanId))
      oldPlan = oldPlanResult.scalar_one_or_none()
      oldPlanName = oldPlan.nameEn if oldPlan else oldPlanId
      user.subscriptionPlan = defaultPlanId
      user.subscriptionExpiresAt = None
      try:
        await sendSubscriptionExpiredEmail(user.email, oldPlanName, defaultPlanName)
      except Exception as e:
        print(f"Failed To Send Expiration Email To {user.email}: {e}")
    await db.commit()
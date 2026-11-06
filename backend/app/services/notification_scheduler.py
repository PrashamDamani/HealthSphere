"""HealthSphere 2.0 notification scheduler.

All queries and notification payloads in this module intentionally match the
current SQLAlchemy models. Background tasks use DatabaseManager.session(), not
its FastAPI async-generator dependency get_session().
"""
from datetime import date, datetime, time, timedelta, timezone
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
import structlog

from app.core.config import get_settings
from app.core.database import get_db_manager
from app.models import (
    AdherenceStatus,
    AppointmentStatus,
    DeliveryStatus,
    MedicationStatus,
    NotificationType,
)
from app.models.appointment import Appointment
from app.models.medication import (
    Medication,
    MedicationAdherence,
    MedicationSchedule,
)
from app.models.notification import Notification, NotificationPreference
from app.models.user import User
from app.models.wellness import PreventiveScreening, Vaccination, WellnessLog
from app.services.email_service import EmailService

settings = get_settings()
logger = structlog.get_logger(__name__)


class NotificationScheduler:
    """Create in-app reminders from persisted user schedules and preferences."""

    _PREFERENCE_FIELD = {
        NotificationType.MEDICATION_REMINDER: "medication_reminders",
        NotificationType.MISSED_MEDICATION: "missed_medication_alerts",
        NotificationType.APPOINTMENT_REMINDER: "appointment_reminders",
        NotificationType.FOLLOW_UP_REMINDER: "follow_up_reminders",
        NotificationType.VACCINATION_REMINDER: "vaccination_reminders",
        NotificationType.SCREENING_REMINDER: "screening_reminders",
        NotificationType.WELLNESS_REMINDER: "wellness_reminders",
    }
    _PREFERENCE_DEFAULT = {
        "medication_reminders": True,
        "missed_medication_alerts": True,
        "appointment_reminders": True,
        "follow_up_reminders": True,
        "vaccination_reminders": True,
        "screening_reminders": True,
        "wellness_reminders": False,
    }

    def __init__(self):
        self.scheduler = AsyncIOScheduler(timezone="UTC")
        self.email_service = EmailService()
        self._running = False

    async def start(self):
        if self._running:
            logger.warning("Scheduler already running")
            return
        self._add_medication_jobs()
        self._add_appointment_jobs()
        self._add_wellness_jobs()
        self._add_cleanup_jobs()
        self.scheduler.start()
        self._running = True
        logger.info("Notification scheduler started", jobs=len(self.scheduler.get_jobs()))

    async def stop(self):
        if not self._running:
            return
        self.scheduler.shutdown(wait=True)
        self._running = False
        logger.info("Notification scheduler stopped")

    def _add_medication_jobs(self):
        self.scheduler.add_job(
            self._check_due_medications,
            IntervalTrigger(minutes=1),
            id="check_due_medications",
            name="Check Due Medications",
            max_instances=1,
            coalesce=True,
        )
        self.scheduler.add_job(
            self._check_missed_medications,
            IntervalTrigger(minutes=5),
            id="check_missed_medications",
            name="Check Missed Medications",
            max_instances=1,
            coalesce=True,
        )
        self.scheduler.add_job(
            self._check_refill_reminders,
            CronTrigger(hour=9, minute=0, timezone="UTC"),
            id="check_refill_reminders",
            name="Check Refill Reminders",
            max_instances=1,
            coalesce=True,
        )

    def _add_appointment_jobs(self):
        # One configurable reminder per appointment is supported by the model.
        # A single five-minute poll respects Appointment.reminder_hours_before
        # and Appointment.reminder_sent without inventing separate 1h/24h flags.
        self.scheduler.add_job(
            self._send_appointment_reminders,
            IntervalTrigger(minutes=5),
            id="appointment_reminders",
            name="Appointment Reminders",
            max_instances=1,
            coalesce=True,
        )
        self.scheduler.add_job(
            self._send_followup_reminders,
            CronTrigger(hour=10, minute=0, timezone="UTC"),
            id="followup_reminders",
            name="Follow-up Reminders",
            max_instances=1,
            coalesce=True,
        )

    def _add_wellness_jobs(self):
        self.scheduler.add_job(
            self._check_vaccination_reminders,
            CronTrigger(hour=9, minute=0, timezone="UTC"),
            id="vaccination_reminders",
            name="Vaccination Reminders",
            max_instances=1,
            coalesce=True,
        )
        self.scheduler.add_job(
            self._check_screening_reminders,
            CronTrigger(hour=9, minute=0, timezone="UTC"),
            id="screening_reminders",
            name="Screening Reminders",
            max_instances=1,
            coalesce=True,
        )
        self.scheduler.add_job(
            self._send_wellness_reminders,
            CronTrigger(hour=20, minute=0, timezone="UTC"),
            id="wellness_reminders",
            name="Wellness Logging Reminders",
            max_instances=1,
            coalesce=True,
        )

    def _add_cleanup_jobs(self):
        self.scheduler.add_job(
            self._cleanup_old_notifications,
            CronTrigger(hour=3, minute=0, timezone="UTC"),
            id="cleanup_notifications",
            name="Cleanup Old Notifications",
            max_instances=1,
            coalesce=True,
        )
        # Retry delivery is intentionally not scheduled until a persisted retry
        # policy and a real transport retry implementation are available.

    async def _get_preference(self, db: AsyncSession, user_id: int) -> Optional[NotificationPreference]:
        return await db.get(NotificationPreference, user_id)

    async def _get_user_timezone(self, db: AsyncSession, user_id: int) -> ZoneInfo:
        preference = await self._get_preference(db, user_id)
        tz_name = preference.timezone if preference and preference.timezone else "UTC"
        try:
            return ZoneInfo(tz_name)
        except (ZoneInfoNotFoundError, ValueError):
            logger.warning("Invalid notification timezone; using UTC", user_id=user_id, timezone=tz_name)
            return ZoneInfo("UTC")

    async def _category_enabled(
        self,
        db: AsyncSession,
        user_id: int,
        notification_type: NotificationType,
    ) -> bool:
        field = self._PREFERENCE_FIELD.get(notification_type)
        if not field:
            return True
        preference = await self._get_preference(db, user_id)
        if preference is None:
            return self._PREFERENCE_DEFAULT.get(field, True)
        return bool(getattr(preference, field, self._PREFERENCE_DEFAULT.get(field, True)))

    async def _create_notification(
        self,
        db: AsyncSession,
        *,
        user_id: int,
        notification_type: NotificationType,
        title: str,
        message: str,
        reference_id: Optional[int],
        reference_type: str,
        event_key: str,
    ) -> Optional[Notification]:
        """Create one notification for a deterministic event, never a duplicate."""
        if not await self._category_enabled(db, user_id, notification_type):
            return None

        existing_result = await db.execute(
            select(Notification).where(
                Notification.user_id == user_id,
                Notification.type == notification_type,
                Notification.reference_type == reference_type,
                Notification.reference_id == reference_id,
            )
        )
        for existing in existing_result.scalars():
            if (existing.extra_data or {}).get("event_key") == event_key:
                return None

        notification = Notification(
            user_id=user_id,
            type=notification_type,
            title=title[:200],
            message=message,
            reference_id=reference_id,
            reference_type=reference_type,
            delivery_status=DeliveryStatus.PENDING,
            delivery_channel="in_app",
            extra_data={"event_key": event_key},
        )
        db.add(notification)
        await db.flush()
        await self._send_email_notification(db, user_id, notification)
        return notification

    async def _send_email_notification(
        self,
        db: AsyncSession,
        user_id: int,
        notification: Notification,
    ) -> None:
        """Send email only when the user's global and category preferences allow it."""
        preference = await self._get_preference(db, user_id)
        if preference is None or not preference.email_enabled:
            return
        if not await self._category_enabled(db, user_id, notification.type):
            return

        user = await db.get(User, user_id)
        if not user or not user.email:
            return
        try:
            await self.email_service.send_notification_email(
                to_email=user.email,
                subject=notification.title,
                body=notification.message,
            )
        except Exception as exc:
            # In-app notification remains stored even if email is unavailable.
            logger.warning(
                "Email notification could not be sent",
                user_id=user_id,
                notification_id=notification.id,
                error=str(exc),
            )

    async def _active_schedules(self, db: AsyncSession):
        now_utc = datetime.now(timezone.utc)
        result = await db.execute(
            select(MedicationSchedule)
            .join(Medication, Medication.id == MedicationSchedule.medication_id)
            .options(selectinload(MedicationSchedule.medication))
            .where(
                MedicationSchedule.reminder_enabled.is_(True),
                Medication.is_active.is_(True),
                Medication.is_deleted.is_(False),
                Medication.status == MedicationStatus.ACTIVE,
                Medication.start_date <= now_utc,
                or_(Medication.end_date.is_(None), Medication.end_date >= now_utc),
            )
        )
        return result.scalars().unique().all()

    async def _check_due_medications(self):
        """Create a reminder when a persisted schedule reaches its reminder time."""
        try:
            async with get_db_manager().session() as db:
                schedules = await self._active_schedules(db)
                for schedule in schedules:
                    medication = schedule.medication
                    tz = await self._get_user_timezone(db, medication.user_id)
                    local_now = datetime.now(tz)
                    if local_now.weekday() not in (schedule.days_of_week or []):
                        continue

                    dose_at = datetime.combine(local_now.date(), schedule.time_of_day, tzinfo=tz)
                    reminder_at = dose_at - timedelta(minutes=max(0, schedule.reminder_minutes_before or 0))
                    seconds_since_reminder = (local_now - reminder_at).total_seconds()
                    # Jobs run every minute. A short grace window catches startup
                    # jitter; the event key below prevents duplicate notifications.
                    if not 0 <= seconds_since_reminder < 90:
                        continue

                    dose = schedule.dosage_override if schedule.dosage_override is not None else medication.dosage
                    dose_text = f"{dose:g} {medication.dosage_unit}"
                    event_key = f"medication-dose:{schedule.id}:{dose_at.isoformat()}"
                    await self._create_notification(
                        db,
                        user_id=medication.user_id,
                        notification_type=NotificationType.MEDICATION_REMINDER,
                        title=f"Medication reminder: {medication.name}",
                        message=(
                            f"It is time for the scheduled dose of {dose_text} of {medication.name}. "
                            "Follow the instructions provided by your healthcare professional."
                        ),
                        reference_id=medication.id,
                        reference_type="medication",
                        event_key=event_key,
                    )
            logger.info("Due medication check completed", schedules_checked=len(schedules))
        except Exception as exc:
            logger.error("Error checking due medications", error=str(exc), exc_info=True)

    async def _check_missed_medications(self):
        """Notify once when a scheduled dose remains unrecorded after 30 minutes."""
        try:
            async with get_db_manager().session() as db:
                schedules = await self._active_schedules(db)
                now_utc = datetime.now(timezone.utc)
                for schedule in schedules:
                    medication = schedule.medication
                    tz = await self._get_user_timezone(db, medication.user_id)
                    local_now = datetime.now(tz)
                    earliest = local_now - timedelta(hours=24)
                    cutoff = local_now - timedelta(minutes=30)

                    for day_offset in (0, 1):
                        due_date = local_now.date() - timedelta(days=day_offset)
                        if due_date.weekday() not in (schedule.days_of_week or []):
                            continue
                        dose_at_local = datetime.combine(due_date, schedule.time_of_day, tzinfo=tz)
                        if not earliest <= dose_at_local <= cutoff:
                            continue
                        dose_at_utc = dose_at_local.astimezone(timezone.utc)
                        adherence_result = await db.execute(
                            select(MedicationAdherence).where(
                                MedicationAdherence.schedule_id == schedule.id,
                                MedicationAdherence.scheduled_time >= dose_at_utc - timedelta(minutes=1),
                                MedicationAdherence.scheduled_time <= dose_at_utc + timedelta(minutes=1),
                            )
                        )
                        adherence = adherence_result.scalar_one_or_none()
                        if adherence and adherence.status != AdherenceStatus.MISSED:
                            continue

                        event_key = f"missed-dose:{schedule.id}:{dose_at_local.isoformat()}"
                        await self._create_notification(
                            db,
                            user_id=medication.user_id,
                            notification_type=NotificationType.MISSED_MEDICATION,
                            title=f"Medication dose not recorded: {medication.name}",
                            message=(
                                f"The scheduled dose of {medication.name} at {schedule.time_of_day.strftime('%H:%M')} "
                                "has not been recorded. Check your medication plan and update the record if needed."
                            ),
                            reference_id=medication.id,
                            reference_type="medication",
                            event_key=event_key,
                        )
            logger.info("Missed medication check completed", schedules_checked=len(schedules))
        except Exception as exc:
            logger.error("Error checking missed medications", error=str(exc), exc_info=True)

    async def _check_refill_reminders(self):
        """Remind users before a medication's recorded end date; do not infer stock."""
        try:
            async with get_db_manager().session() as db:
                result = await db.execute(
                    select(Medication).where(
                        Medication.is_active.is_(True),
                        Medication.is_deleted.is_(False),
                        Medication.status == MedicationStatus.ACTIVE,
                        Medication.refill_reminder_enabled.is_(True),
                        Medication.end_date.is_not(None),
                    )
                )
                medications = result.scalars().all()
                for medication in medications:
                    tz = await self._get_user_timezone(db, medication.user_id)
                    local_today = datetime.now(tz).date()
                    end_at = medication.end_date
                    if end_at.tzinfo is None:
                        end_at = end_at.replace(tzinfo=timezone.utc)
                    end_date = end_at.astimezone(tz).date()
                    days_remaining = (end_date - local_today).days
                    if not 0 <= days_remaining <= max(0, medication.refill_days_before or 0):
                        continue
                    event_key = f"medication-refill:{medication.id}:{end_date.isoformat()}"
                    await self._create_notification(
                        db,
                        user_id=medication.user_id,
                        notification_type=NotificationType.MEDICATION_REMINDER,
                        title=f"Review upcoming medication end date: {medication.name}",
                        message=(
                            f"The recorded end date for {medication.name} is {end_date.isoformat()} "
                            f"({days_remaining} days away). Contact your prescriber or pharmacist in advance "
                            "if you need guidance about continued treatment. Do not change your dose based on this reminder."
                        ),
                        reference_id=medication.id,
                        reference_type="medication",
                        event_key=event_key,
                    )
            logger.info("Medication refill reminder check completed", medications_checked=len(medications))
        except Exception as exc:
            logger.error("Error checking refill reminders", error=str(exc), exc_info=True)

    async def _send_appointment_reminders(self):
        """Send the single reminder configured on each upcoming appointment."""
        try:
            now_utc = datetime.now(timezone.utc)
            statuses = [AppointmentStatus.REQUESTED, AppointmentStatus.SCHEDULED, AppointmentStatus.CONFIRMED]
            async with get_db_manager().session() as db:
                result = await db.execute(
                    select(Appointment)
                    .options(selectinload(Appointment.doctor))
                    .where(
                        Appointment.is_deleted.is_(False),
                        Appointment.reminder_enabled.is_(True),
                        Appointment.reminder_sent.is_(False),
                        Appointment.status.in_(statuses),
                        Appointment.appointment_date > now_utc,
                    )
                )
                appointments = result.scalars().unique().all()
                for appointment in appointments:
                    tz = await self._get_user_timezone(db, appointment.user_id)
                    local_now = datetime.now(tz)
                    appointment_at = appointment.appointment_date
                    if appointment_at.tzinfo is None:
                        appointment_at = appointment_at.replace(tzinfo=timezone.utc)
                    appointment_local = appointment_at.astimezone(tz)
                    reminder_at = appointment_local - timedelta(hours=max(0, appointment.reminder_hours_before or 0))
                    if local_now < reminder_at or local_now >= appointment_local:
                        continue
                    doctor_text = f" with {appointment.doctor.name}" if appointment.doctor else ""
                    event_key = f"appointment-reminder:{appointment.id}"
                    notification = await self._create_notification(
                        db,
                        user_id=appointment.user_id,
                        notification_type=NotificationType.APPOINTMENT_REMINDER,
                        title="Upcoming appointment reminder",
                        message=(
                            f"Your appointment{doctor_text} is scheduled for "
                            f"{appointment_local.strftime('%d %b %Y at %I:%M %p %Z')}."
                        ),
                        reference_id=appointment.id,
                        reference_type="appointment",
                        event_key=event_key,
                    )
                    if notification:
                        appointment.reminder_sent = True
            logger.info("Appointment reminder check completed", appointments_checked=len(appointments))
        except Exception as exc:
            logger.error("Error sending appointment reminders", error=str(exc), exc_info=True)

    async def _send_followup_reminders(self):
        """Notify about follow-ups scheduled within the next 24 hours."""
        try:
            now_utc = datetime.now(timezone.utc)
            async with get_db_manager().session() as db:
                result = await db.execute(
                    select(Appointment)
                    .options(selectinload(Appointment.doctor))
                    .where(
                        Appointment.is_deleted.is_(False),
                        Appointment.status == AppointmentStatus.COMPLETED,
                        Appointment.follow_up_required.is_(True),
                        Appointment.follow_up_date.is_not(None),
                        Appointment.follow_up_date >= now_utc,
                        Appointment.follow_up_date <= now_utc + timedelta(hours=24),
                    )
                )
                appointments = result.scalars().unique().all()
                for appointment in appointments:
                    followup_at = appointment.follow_up_date
                    if followup_at.tzinfo is None:
                        followup_at = followup_at.replace(tzinfo=timezone.utc)
                    tz = await self._get_user_timezone(db, appointment.user_id)
                    local_followup = followup_at.astimezone(tz)
                    event_key = f"follow-up:{appointment.id}:{followup_at.isoformat()}"
                    await self._create_notification(
                        db,
                        user_id=appointment.user_id,
                        notification_type=NotificationType.FOLLOW_UP_REMINDER,
                        title="Upcoming follow-up",
                        message=f"Your follow-up is scheduled for {local_followup.strftime('%d %b %Y at %I:%M %p %Z')}.",
                        reference_id=appointment.id,
                        reference_type="appointment",
                        event_key=event_key,
                    )
            logger.info("Follow-up reminder check completed", appointments_checked=len(appointments))
        except Exception as exc:
            logger.error("Error sending follow-up reminders", error=str(exc), exc_info=True)

    async def _check_vaccination_reminders(self):
        """Send each enabled vaccination reminder once, using its configured lead time."""
        try:
            async with get_db_manager().session() as db:
                result = await db.execute(
                    select(Vaccination).where(
                        Vaccination.is_deleted.is_(False),
                        Vaccination.reminder_enabled.is_(True),
                        Vaccination.next_due_date.is_not(None),
                        Vaccination.reminder_sent.is_(False),
                    )
                )
                vaccinations = result.scalars().all()
                for vaccination in vaccinations:
                    today = datetime.now(await self._get_user_timezone(db, vaccination.user_id)).date()
                    days_until = (vaccination.next_due_date - today).days
                    if days_until > max(0, vaccination.reminder_days_before or 0):
                        continue
                    event_key = f"vaccination:{vaccination.id}:{vaccination.next_due_date.isoformat()}"
                    notification = await self._create_notification(
                        db,
                        user_id=vaccination.user_id,
                        notification_type=NotificationType.VACCINATION_REMINDER,
                        title=f"Vaccination reminder: {vaccination.vaccine_name}",
                        message=(
                            f"The recorded due date for {vaccination.vaccine_name} is "
                            f"{vaccination.next_due_date.isoformat()}. Confirm timing with your healthcare provider."
                        ),
                        reference_id=vaccination.id,
                        reference_type="vaccination",
                        event_key=event_key,
                    )
                    if notification:
                        vaccination.reminder_sent = True
            logger.info("Vaccination reminder check completed", vaccinations_checked=len(vaccinations))
        except Exception as exc:
            logger.error("Error checking vaccination reminders", error=str(exc), exc_info=True)

    async def _check_screening_reminders(self):
        """Send each enabled screening reminder once, using its configured lead time."""
        try:
            async with get_db_manager().session() as db:
                result = await db.execute(
                    select(PreventiveScreening).where(
                        PreventiveScreening.is_deleted.is_(False),
                        PreventiveScreening.reminder_enabled.is_(True),
                        PreventiveScreening.next_due_date.is_not(None),
                        PreventiveScreening.reminder_sent.is_(False),
                    )
                )
                screenings = result.scalars().all()
                for screening in screenings:
                    today = datetime.now(await self._get_user_timezone(db, screening.user_id)).date()
                    days_until = (screening.next_due_date - today).days
                    if days_until > max(0, screening.reminder_days_before or 0):
                        continue
                    event_key = f"screening:{screening.id}:{screening.next_due_date.isoformat()}"
                    notification = await self._create_notification(
                        db,
                        user_id=screening.user_id,
                        notification_type=NotificationType.SCREENING_REMINDER,
                        title=f"Screening reminder: {screening.screening_name}",
                        message=(
                            f"The recorded due date for {screening.screening_name} is "
                            f"{screening.next_due_date.isoformat()}. Confirm timing with your healthcare provider."
                        ),
                        reference_id=screening.id,
                        reference_type="screening",
                        event_key=event_key,
                    )
                    if notification:
                        screening.reminder_sent = True
            logger.info("Screening reminder check completed", screenings_checked=len(screenings))
        except Exception as exc:
            logger.error("Error checking screening reminders", error=str(exc), exc_info=True)

    async def _send_wellness_reminders(self):
        """Send one daily reminder to users who enabled wellness reminders."""
        try:
            async with get_db_manager().session() as db:
                pref_result = await db.execute(
                    select(NotificationPreference).where(NotificationPreference.wellness_reminders.is_(True))
                )
                preferences = pref_result.scalars().all()
                sent = 0
                for preference in preferences:
                    user = await db.get(User, preference.user_id)
                    if not user or not user.is_active or user.is_deleted:
                        continue
                    tz = await self._get_user_timezone(db, user.id)
                    local_today = datetime.now(tz).date()
                    log_result = await db.execute(
                        select(WellnessLog.id).where(
                            WellnessLog.user_id == user.id,
                            WellnessLog.log_date == local_today,
                            WellnessLog.is_deleted.is_(False),
                        ).limit(1)
                    )
                    if log_result.scalar_one_or_none() is not None:
                        continue
                    notification = await self._create_notification(
                        db,
                        user_id=user.id,
                        notification_type=NotificationType.WELLNESS_REMINDER,
                        title="Daily wellness check-in",
                        message="You enabled daily wellness reminders. Record any metrics you wish to track today.",
                        reference_id=None,
                        reference_type="wellness",
                        event_key=f"wellness-daily:{local_today.isoformat()}",
                    )
                    if notification:
                        sent += 1
            logger.info("Wellness reminder check completed", reminders_created=sent)
        except Exception as exc:
            logger.error("Error sending wellness reminders", error=str(exc), exc_info=True)

    async def _cleanup_old_notifications(self):
        """Permanently remove read notifications older than 90 days."""
        try:
            cutoff = datetime.now(timezone.utc) - timedelta(days=90)
            async with get_db_manager().session() as db:
                result = await db.execute(
                    delete(Notification).where(
                        Notification.created_at < cutoff,
                        Notification.delivery_status == DeliveryStatus.READ,
                    )
                )
                logger.info("Old read notifications cleaned up", count=result.rowcount or 0)
        except Exception as exc:
            logger.error("Error cleaning up notifications", error=str(exc), exc_info=True)


notification_scheduler = NotificationScheduler()


async def start_notification_scheduler():
    if settings.NOTIFICATION_SCHEDULER_ENABLED:
        await notification_scheduler.start()


async def stop_notification_scheduler():
    await notification_scheduler.stop()

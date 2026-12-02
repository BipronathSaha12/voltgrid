from datetime import timedelta
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.utils import timezone
from orders.models import Order, ProcessedStripeEvent


class Command(BaseCommand):
    help = "Expires abandoned pending orders, prunes old Stripe webhook records, and flushes expired JWT tokens."

    def add_arguments(self, parser):
        parser.add_argument(
            "--pending-hours",
            type=int,
            default=24,
            help="Mark Pending orders older than this many hours as Failed (default: 24).",
        )
        parser.add_argument(
            "--webhook-days",
            type=int,
            default=90,
            help="Delete ProcessedStripeEvent records older than this many days (default: 90).",
        )
        parser.add_argument(
            "--skip-tokens",
            action="store_true",
            help="Skip running rest_framework_simplejwt flushexpiredtokens.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Preview counts without modifying the database.",
        )

    def handle(self, *args, **options):
        pending_hours = max(1, int(options["pending_hours"]))
        webhook_days = max(1, int(options["webhook_days"]))
        skip_tokens = bool(options["skip_tokens"])
        dry_run = bool(options["dry_run"])

        now = timezone.now()
        pending_cutoff = now - timedelta(hours=pending_hours)
        webhook_cutoff = now - timedelta(days=webhook_days)

        stale_orders_qs = Order.objects.filter(
            payment_status=Order.STATUS_PENDING,
            created_at__lt=pending_cutoff,
        )
        stale_events_qs = ProcessedStripeEvent.objects.filter(
            processed_at__lt=webhook_cutoff,
        )

        if dry_run:
            pending_count = stale_orders_qs.count()
            event_count = stale_events_qs.count()
            self.stdout.write(
                self.style.WARNING(
                    f"[DRY RUN] Would expire {pending_count} stale Pending order(s), "
                    f"prune {event_count} ProcessedStripeEvent row(s), and flush expired JWT tokens."
                )
            )
            return

        expired_orders = stale_orders_qs.update(
            payment_status=Order.STATUS_FAILED,
            updated_at=now,
        )
        pruned_events, _ = stale_events_qs.delete()

        flushed_tokens = False
        if not skip_tokens:
            call_command("flushexpiredtokens", verbosity=0)
            flushed_tokens = True

        self.stdout.write(
            self.style.SUCCESS(
                f"Pruning complete: expired {expired_orders} stale Pending order(s), "
                f"deleted {pruned_events} old ProcessedStripeEvent record(s), "
                f"flushed expired JWT tokens: {flushed_tokens}."
            )
        )
